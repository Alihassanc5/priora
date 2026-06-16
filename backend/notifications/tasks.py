from datetime import timedelta

from celery import shared_task
from django.conf import settings
from django.db.models import Q
from django.utils import timezone


@shared_task
def send_reminders():
    from accounts.models import User
    from tasks.models import TaskItem

    now = timezone.now()
    for user in User.objects.all():
        user_settings = getattr(user, "settings", None)
        interval_hours = user_settings.reminder_interval_hours if user_settings else 4

        cutoff = now - timedelta(hours=interval_hours)
        tasks = (
            TaskItem.objects.filter(
                user=user,
                status="pending",
                is_actionable=True,
                final_score__gte=settings.PRIORITY_THRESHOLD,
            )
            .filter(Q(snooze_until__isnull=True) | Q(snooze_until__lte=now))
            .filter(Q(last_reminded_at__isnull=True) | Q(last_reminded_at__lte=cutoff))
            .order_by("-final_score")[:10]
        )

        if not tasks:
            continue

        _deliver_reminder(user, list(tasks))
        TaskItem.objects.filter(id__in=[t.id for t in tasks]).update(last_reminded_at=now)


@shared_task
def send_daily_digests():
    from accounts.models import User
    from tasks.models import TaskItem

    now = timezone.now()
    current_hour = now.hour

    for user in User.objects.all():
        user_settings = getattr(user, "settings", None)
        digest_hour = user_settings.daily_digest_hour if user_settings else 9
        if digest_hour != current_hour:
            continue

        tasks = list(
            TaskItem.objects.filter(
                user=user,
                status="pending",
                is_actionable=True,
                final_score__gte=settings.PRIORITY_THRESHOLD,
            ).order_by("-final_score")[:10]
        )
        if not tasks:
            continue

        _deliver_digest(user, tasks)


def _deliver_reminder(user, tasks):
    from notifications.push import send_push_to_user

    lines = [f"• [{t.final_score}] {t.title}" for t in tasks[:5]]
    title = f"{len(tasks)} task(s) need your attention"

    send_push_to_user(
        user,
        {
            "title": title,
            "body": lines[0] if lines else "Check your inbox",
            "url": "/inbox",
        },
    )


def _deliver_digest(user, tasks):
    from notifications.push import send_push_to_user

    lines = [f"• [{t.final_score}] {t.title}" for t in tasks[:10]]
    title = f"Daily digest: {len(tasks)} priority tasks"

    send_push_to_user(
        user,
        {
            "title": title,
            "body": lines[0] if lines else "No tasks today",
            "url": "/inbox",
        },
    )
