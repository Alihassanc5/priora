import hashlib
import hmac
import logging
import time
from datetime import datetime, timezone as dt_timezone
from urllib.parse import urlencode

import requests
from django.conf import settings
from django.utils import timezone
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError

from integrations.models import IntegrationAccount
from rules.engine import MessageContext
from tasks.pipeline import process_message

logger = logging.getLogger(__name__)

SKIP_MESSAGE_SUBTYPES = {
    "bot_message",
    "message_changed",
    "message_deleted",
    "channel_join",
    "channel_leave",
}


def verify_slack_signature(request) -> bool:
    timestamp = request.headers.get("X-Slack-Request-Timestamp", "")
    signature = request.headers.get("X-Slack-Signature", "")
    if not timestamp or not signature or not settings.SLACK_SIGNING_SECRET:
        return False

    if abs(time.time() - int(timestamp)) > 60 * 5:
        return False

    sig_basestring = f"v0:{timestamp}:{request.body.decode('utf-8')}"
    computed = (
        "v0="
        + hmac.new(
            settings.SLACK_SIGNING_SECRET.encode(),
            sig_basestring.encode(),
            hashlib.sha256,
        ).hexdigest()
    )
    return hmac.compare_digest(computed, signature)


def build_slack_oauth_url(state: str) -> str:
    params = {
        "client_id": settings.SLACK_CLIENT_ID,
        "user_scope": ",".join(settings.SLACK_USER_SCOPES),
        "redirect_uri": settings.SLACK_REDIRECT_URI,
        "state": state,
    }
    if settings.SLACK_BOT_SCOPES:
        params["scope"] = ",".join(settings.SLACK_BOT_SCOPES)
    return f"https://slack.com/oauth/v2/authorize?{urlencode(params)}"


def exchange_slack_code(code: str) -> dict:
    response = requests.post(
        "https://slack.com/api/oauth.v2.access",
        data={
            "client_id": settings.SLACK_CLIENT_ID,
            "client_secret": settings.SLACK_CLIENT_SECRET,
            "code": code,
            "redirect_uri": settings.SLACK_REDIRECT_URI,
        },
        timeout=15,
    )
    response.raise_for_status()
    data = response.json()
    if not data.get("ok"):
        raise ValueError(data.get("error", "Slack OAuth failed"))
    return data


def build_google_oauth_url(state: str) -> str:
    params = {
        "client_id": settings.GOOGLE_CLIENT_ID,
        "redirect_uri": settings.GOOGLE_REDIRECT_URI,
        "response_type": "code",
        "scope": " ".join(settings.GOOGLE_SCOPES),
        "access_type": "offline",
        "prompt": "consent",
        "state": state,
    }
    return f"https://accounts.google.com/o/oauth2/v2/auth?{urlencode(params)}"


def exchange_google_code(code: str) -> dict:
    response = requests.post(
        "https://oauth2.googleapis.com/token",
        data={
            "client_id": settings.GOOGLE_CLIENT_ID,
            "client_secret": settings.GOOGLE_CLIENT_SECRET,
            "code": code,
            "grant_type": "authorization_code",
            "redirect_uri": settings.GOOGLE_REDIRECT_URI,
        },
        timeout=15,
    )
    response.raise_for_status()
    return response.json()


def get_slack_user_client(account: IntegrationAccount) -> WebClient:
    token = account.user_access_token
    if not token:
        raise ValueError("Slack user token missing — reconnect Slack in Priora")
    return WebClient(token=token)


def sync_slack_account(account: IntegrationAccount):
    if not account.user_access_token:
        logger.warning(
            "Slack sync skipped for user %s: no user token (reconnect Slack)",
            account.user_id,
        )
        return

    try:
        client = get_slack_user_client(account)
        conversations = _list_user_conversations(client)
        slack_user_id = account.metadata.get("slack_user_id", "")
        team_id = account.metadata.get("team_id", "")

        for conv in conversations:
            channel_id = conv["id"]
            is_dm = conv.get("is_im", False)
            is_mpim = conv.get("is_mpim", False)

            try:
                history = client.conversations_history(
                    channel=channel_id,
                    limit=settings.SLACK_SYNC_MESSAGES_PER_CONVERSATION,
                )
            except SlackApiError as exc:
                logger.warning(
                    "Slack history failed channel=%s user=%s: %s",
                    channel_id,
                    account.user_id,
                    exc.response.get("error"),
                )
                continue

            for msg in history.get("messages", []):
                _process_slack_message(
                    account,
                    channel_id=channel_id,
                    msg=msg,
                    is_dm=is_dm,
                    is_mpim=is_mpim,
                    slack_user_id=slack_user_id,
                    team_id=team_id,
                    skip_if_exists=True,
                    user_client=client,
                )

    except Exception as exc:
        logger.exception("Slack sync failed for user %s: %s", account.user_id, exc)


def _list_user_conversations(client: WebClient) -> list:
    conversations = []
    cursor = None
    max_conversations = settings.SLACK_SYNC_MAX_CONVERSATIONS

    while len(conversations) < max_conversations:
        limit = min(200, max_conversations - len(conversations))
        response = client.users_conversations(
            types="public_channel,private_channel,im,mpim",
            exclude_archived=True,
            limit=limit,
            cursor=cursor,
        )
        conversations.extend(response.get("channels", []))
        cursor = response.get("response_metadata", {}).get("next_cursor")
        if not cursor:
            break

    return conversations[:max_conversations]


def ingest_slack_event(account: IntegrationAccount, event: dict):
    if _should_skip_message(event):
        return

    slack_user_id = account.metadata.get("slack_user_id", "")
    team_id = account.metadata.get("team_id", "")
    channel_type = event.get("channel_type", "")
    is_dm = channel_type == "im"
    is_mpim = channel_type == "mpim"

    try:
        client = get_slack_user_client(account)
    except ValueError:
        client = None

    _process_slack_message(
        account,
        channel_id=event.get("channel", ""),
        msg=event,
        is_dm=is_dm,
        is_mpim=is_mpim,
        slack_user_id=slack_user_id,
        team_id=team_id,
        skip_if_exists=False,
        user_client=client,
    )


def _should_skip_message(msg: dict) -> bool:
    if msg.get("bot_id"):
        return True
    if msg.get("subtype") in SKIP_MESSAGE_SUBTYPES:
        return True
    if not msg.get("user") and not msg.get("text"):
        return True
    return False


def _process_slack_message(
    account: IntegrationAccount,
    channel_id: str,
    msg: dict,
    *,
    is_dm: bool,
    is_mpim: bool,
    slack_user_id: str,
    team_id: str,
    skip_if_exists: bool,
    user_client: WebClient | None,
):
    if _should_skip_message(msg):
        return

    text = msg.get("text", "")
    user_id = msg.get("user", "")
    ts = msg.get("ts", "")

    is_mention = bool(slack_user_id) and f"<@{slack_user_id}>" in text

    sender_name = user_id
    if user_client and user_id:
        try:
            user_info = user_client.users_info(user=user_id)
            if user_info.get("ok"):
                profile = user_info["user"].get("profile", {})
                sender_name = profile.get("real_name") or profile.get("display_name") or user_id
        except SlackApiError:
            pass

    thread_url = f"https://slack.com/app_redirect?team={team_id}&channel={channel_id}&message_ts={ts}"

    received_at = timezone.now()
    try:
        received_at = datetime.fromtimestamp(float(ts), tz=dt_timezone.utc)
    except (TypeError, ValueError):
        pass

    context = MessageContext(
        source="slack",
        title=text[:200] if text else "Slack message",
        body=text,
        sender_name=sender_name,
        sender_id=user_id,
        is_dm=is_dm or is_mpim,
        is_mention=is_mention,
        channel_id=channel_id,
    )

    external_id = f"{channel_id}:{ts}"
    process_message(
        account.user,
        context,
        external_id=external_id,
        skip_if_exists=skip_if_exists,
        thread_url=thread_url,
        received_at=received_at,
    )
