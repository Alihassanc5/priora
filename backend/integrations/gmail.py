import base64
import logging
from datetime import timedelta
from email.utils import parsedate_to_datetime

from django.conf import settings
from django.utils import timezone
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

from integrations.models import IntegrationAccount
from rules.engine import MessageContext
from tasks.pipeline import process_message

logger = logging.getLogger(__name__)


def get_google_credentials(account: IntegrationAccount) -> Credentials:
    creds = Credentials(
        token=account.access_token,
        refresh_token=account.refresh_token or None,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=settings.GOOGLE_CLIENT_ID,
        client_secret=settings.GOOGLE_CLIENT_SECRET,
        scopes=settings.GOOGLE_SCOPES,
    )
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        account.access_token = creds.token
        if creds.expiry:
            account.token_expires_at = creds.expiry
        account.save(update_fields=["access_token_encrypted", "token_expires_at", "updated_at"])
    return creds


GMAIL_SYNC_MAX_RESULTS = 20


def sync_gmail_account(account: IntegrationAccount):
    if not settings.GOOGLE_CLIENT_ID:
        logger.warning("Google OAuth not configured")
        return

    try:
        creds = get_google_credentials(account)
        service = build("gmail", "v1", credentials=creds)
        results = (
            service.users()
            .messages()
            .list(userId="me", labelIds=["INBOX"], maxResults=GMAIL_SYNC_MAX_RESULTS)
            .execute()
        )
        messages = results.get("messages", [])

        for msg_ref in messages:
            try:
                msg = (
                    service.users()
                    .messages()
                    .get(userId="me", id=msg_ref["id"], format="full")
                    .execute()
                )
                _process_gmail_message(account, msg)
            except Exception as exc:
                logger.exception("Failed to process Gmail message %s: %s", msg_ref["id"], exc)
    except Exception as exc:
        logger.exception("Gmail sync failed for user %s: %s", account.user_id, exc)


def _process_gmail_message(account: IntegrationAccount, msg: dict):
    headers = {h["name"].lower(): h["value"] for h in msg.get("payload", {}).get("headers", [])}
    subject = headers.get("subject", "(no subject)")
    sender = headers.get("from", "")
    sender_email = _extract_email(sender)
    sender_name = _extract_name(sender)
    body = _extract_body(msg.get("payload", {}))
    snippet = msg.get("snippet", body[:200])

    received_at = timezone.now()
    if date_header := headers.get("date"):
        try:
            received_at = parsedate_to_datetime(date_header)
            if timezone.is_naive(received_at):
                received_at = timezone.make_aware(received_at)
        except Exception:
            pass

    thread_id = msg.get("threadId", msg["id"])
    thread_url = f"https://mail.google.com/mail/u/0/#inbox/{thread_id}"

    context = MessageContext(
        source="gmail",
        title=subject,
        body=body or snippet,
        sender_name=sender_name,
        sender_email=sender_email,
        sender_id=sender_email,
    )

    process_message(
        account.user,
        context,
        external_id=msg["id"],
        skip_if_exists=True,
        thread_url=thread_url,
        received_at=received_at,
    )


def _extract_email(from_header: str) -> str:
    if "<" in from_header:
        return from_header.split("<")[-1].rstrip(">").strip().lower()
    return from_header.strip().lower()


def _extract_name(from_header: str) -> str:
    if "<" in from_header:
        return from_header.split("<")[0].strip().strip('"')
    return from_header


def _extract_body(payload: dict) -> str:
    if payload.get("body", {}).get("data"):
        return base64.urlsafe_b64decode(payload["body"]["data"]).decode("utf-8", errors="replace")

    parts = payload.get("parts", [])
    for part in parts:
        if part.get("mimeType") == "text/plain" and part.get("body", {}).get("data"):
            return base64.urlsafe_b64decode(part["body"]["data"]).decode("utf-8", errors="replace")
        if part.get("parts"):
            nested = _extract_body(part)
            if nested:
                return nested
    return ""
