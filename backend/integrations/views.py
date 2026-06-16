from django.conf import settings
from django.shortcuts import redirect
from django.utils import timezone
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import IntegrationAccount
from .oauth_state import create_oauth_state, verify_oauth_state
from .serializers import IntegrationAccountSerializer
from .slack import (
    build_google_oauth_url,
    build_slack_oauth_url,
    exchange_google_code,
    exchange_slack_code,
    verify_slack_signature,
)
from .tasks import ingest_slack_message


class IntegrationListView(APIView):
    def get(self, request):
        accounts = IntegrationAccount.objects.filter(user=request.user)
        return Response(IntegrationAccountSerializer(accounts, many=True).data)


class GoogleConnectView(APIView):
    def get(self, request):
        if not settings.GOOGLE_CLIENT_ID:
            return Response({"detail": "Google OAuth not configured."}, status=503)
        state = create_oauth_state(request.user.id, "google")
        return Response({"url": build_google_oauth_url(state)})


class GoogleCallbackView(APIView):
    permission_classes = [permissions.AllowAny]
    authentication_classes = []

    def get(self, request):
        state = request.GET.get("state")
        code = request.GET.get("code")
        user_id = verify_oauth_state(state or "", "google")

        if not code or not user_id:
            return redirect(f"{settings.FRONTEND_URL}/settings/integrations?error=oauth_failed")

        from accounts.models import User

        try:
            token_data = exchange_google_code(code)
            user = User.objects.get(id=user_id)
        except Exception:
            return redirect(f"{settings.FRONTEND_URL}/settings/integrations?error=oauth_failed")

        expires_at = None
        if expires_in := token_data.get("expires_in"):
            expires_at = timezone.now() + timezone.timedelta(seconds=int(expires_in))

        account, _ = IntegrationAccount.objects.update_or_create(
            user=user,
            provider="google",
            defaults={
                "token_expires_at": expires_at,
                "external_user_id": "",
                "metadata": {},
            },
        )
        account.access_token = token_data.get("access_token", "")
        account.refresh_token = token_data.get("refresh_token", account.refresh_token)
        account.save()

        from integrations.gmail import get_google_credentials
        from googleapiclient.discovery import build

        try:
            creds = get_google_credentials(account)
            profile = build("oauth2", "v2", credentials=creds).userinfo().get().execute()
            account.external_user_id = profile.get("id", "")
            account.metadata = {"email": profile.get("email", "")}
            account.save(update_fields=["external_user_id", "metadata", "updated_at"])
        except Exception:
            pass

        return redirect(f"{settings.FRONTEND_URL}/settings/integrations?connected=google")


class GoogleDisconnectView(APIView):
    def delete(self, request):
        IntegrationAccount.objects.filter(user=request.user, provider="google").delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class SlackConnectView(APIView):
    def get(self, request):
        if not settings.SLACK_CLIENT_ID:
            return Response({"detail": "Slack OAuth not configured."}, status=503)
        state = create_oauth_state(request.user.id, "slack")
        return Response({"url": build_slack_oauth_url(state)})


class SlackCallbackView(APIView):
    permission_classes = [permissions.AllowAny]
    authentication_classes = []

    def get(self, request):
        state = request.GET.get("state")
        code = request.GET.get("code")
        user_id = verify_oauth_state(state or "", "slack")

        if not code or not user_id:
            return redirect(f"{settings.FRONTEND_URL}/settings/integrations?error=oauth_failed")

        from accounts.models import User

        try:
            data = exchange_slack_code(code)
            user = User.objects.get(id=user_id)
        except Exception:
            return redirect(f"{settings.FRONTEND_URL}/settings/integrations?error=oauth_failed")

        authed = data.get("authed_user", {})
        team = data.get("team", {})

        account, _ = IntegrationAccount.objects.update_or_create(
            user=user,
            provider="slack",
            defaults={
                "external_user_id": authed.get("id", ""),
                "metadata": {
                    "team_id": team.get("id", ""),
                    "team_name": team.get("name", ""),
                    "slack_user_id": authed.get("id", ""),
                },
            },
        )
        account.access_token = data.get("access_token", "")
        account.user_access_token = authed.get("access_token", "")
        account.save()

        from integrations.tasks import sync_slack_for_user

        sync_slack_for_user.delay(user.id)

        return redirect(f"{settings.FRONTEND_URL}/settings/integrations?connected=slack")


class SlackDisconnectView(APIView):
    def delete(self, request):
        IntegrationAccount.objects.filter(user=request.user, provider="slack").delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class SlackEventsView(APIView):
    permission_classes = [permissions.AllowAny]
    authentication_classes = []

    def post(self, request):
        import json
        import logging

        logger = logging.getLogger(__name__)

        if not verify_slack_signature(request):
            logger.warning("Slack event rejected: invalid signature")
            return Response({"detail": "Invalid signature."}, status=403)

        try:
            payload = json.loads(request.body.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            payload = request.data

        if payload.get("type") == "url_verification":
            return Response({"challenge": payload.get("challenge")})

        event = payload.get("event", {})
        team_id = payload.get("team_id")
        event_type = event.get("type")

        if event_type not in ("message", "app_mention"):
            return Response({"ok": True})

        accounts = IntegrationAccount.objects.filter(
            provider="slack", metadata__team_id=team_id
        )
        if not accounts.exists():
            logger.warning("Slack event for unknown team_id=%s type=%s", team_id, event_type)
            return Response({"ok": True})

        logger.info(
            "Slack event received: type=%s team=%s channel=%s text=%s accounts=%s",
            event_type,
            team_id,
            event.get("channel"),
            (event.get("text") or "")[:80],
            accounts.count(),
        )

        for account in accounts:
            ingest_slack_message.delay(account.id, event)

        return Response({"ok": True})
