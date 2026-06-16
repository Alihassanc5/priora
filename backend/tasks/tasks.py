from celery import shared_task
from django.utils import timezone

from .models import TaskItem


@shared_task
def activate_snoozed_tasks():
    TaskItem.objects.filter(
        status="snoozed",
        snooze_until__isnull=False,
        snooze_until__lte=timezone.now(),
    ).update(status="pending", snooze_until=None)
