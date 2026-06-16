import json
import logging

from django.conf import settings
from django.utils import timezone
from pywebpush import WebPushException, webpush

logger = logging.getLogger(__name__)


def send_web_push(subscription, payload: dict):
    if not settings.VAPID_PRIVATE_KEY or not settings.VAPID_PUBLIC_KEY:
        logger.warning("VAPID keys not configured, skipping push")
        return False

    subscription_info = {
        "endpoint": subscription.endpoint,
        "keys": {
            "p256dh": subscription.p256dh_key,
            "auth": subscription.auth_key,
        },
    }

    try:
        webpush(
            subscription_info=subscription_info,
            data=json.dumps(payload),
            vapid_private_key=settings.VAPID_PRIVATE_KEY,
            vapid_claims={"sub": settings.VAPID_CONTACT_EMAIL},
        )
        subscription.last_used_at = timezone.now()
        subscription.save(update_fields=["last_used_at"])
        return True
    except WebPushException as exc:
        logger.warning("Web push failed: %s", exc)
        if exc.response and exc.response.status_code in (404, 410):
            subscription.delete()
        return False


def send_push_to_user(user, payload: dict):
    from notifications.models import PushSubscription

    settings_obj = getattr(user, "settings", None)
    if settings_obj and not settings_obj.push_enabled:
        return 0

    sent = 0
    for sub in PushSubscription.objects.filter(user=user):
        if send_web_push(sub, payload):
            sent += 1
    return sent


def send_task_push_notification(task):
    payload = {
        "title": f"Priority: {task.title[:80]}",
        "body": task.ai_summary or task.ai_reason or "New high-priority task",
        "url": f"/inbox/{task.id}",
        "task_id": task.id,
    }
    send_push_to_user(task.user, payload)
