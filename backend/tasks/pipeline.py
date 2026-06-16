import logging

from django.conf import settings

from ai.scorer import triage_message
from rules.engine import MessageContext, evaluate_rules

logger = logging.getLogger(__name__)


def process_message(user, context: MessageContext, external_id: str, *, skip_if_exists=False, **task_fields):
    from tasks.models import TaskItem

    if skip_if_exists and TaskItem.objects.filter(
        user=user, source=context.source, external_id=external_id
    ).exists():
        return None

    rule_result = evaluate_rules(user, context)
    triage = triage_message(context, rule_result.matched_rules)

    final_score = 0
    status = "filtered"

    if triage["is_actionable"]:
        final_score = min(rule_result.score + triage["score"], 100)
        if final_score >= settings.PRIORITY_THRESHOLD:
            status = "pending"
        else:
            status = "filtered"
    else:
        final_score = min(rule_result.score + triage["score"], 100)
        status = "filtered"

    defaults = {
        "title": context.title,
        "body": context.body,
        "sender_name": context.sender_name,
        "sender_id": context.sender_id,
        "thread_url": task_fields.get("thread_url", ""),
        "received_at": task_fields.get("received_at"),
        "rule_score": rule_result.score,
        "ai_score": triage["score"],
        "final_score": final_score,
        "ai_summary": triage["summary"],
        "ai_reason": triage["reason"],
        "is_actionable": triage["is_actionable"],
        "matched_rules": rule_result.matched_rules,
        "noise_category": triage.get("noise_category", ""),
        "status": status,
    }

    task, created = TaskItem.objects.update_or_create(
        user=user,
        source=context.source,
        external_id=external_id,
        defaults={k: v for k, v in defaults.items() if v is not None},
    )

    if created and task.is_in_inbox and task.final_score >= settings.HIGH_PRIORITY_PUSH_THRESHOLD:
        from notifications.push import send_task_push_notification

        send_task_push_notification(task)

    return task


def rescore_task(task_id):
    from tasks.models import TaskItem

    try:
        task = TaskItem.objects.get(id=task_id)
    except TaskItem.DoesNotExist:
        return

    if task.status == "done":
        return

    is_dm = False
    is_mention = False
    if task.source == "slack":
        channel_id = task.external_id.split(":")[0] if ":" in task.external_id else ""
        is_dm = channel_id.startswith("D")
        is_mention = "<@" in task.body

    context = MessageContext(
        source=task.source,
        title=task.title,
        body=task.body,
        sender_name=task.sender_name,
        sender_id=task.sender_id,
        sender_email=task.sender_id if task.source == "gmail" else "",
        is_dm=is_dm,
        is_mention=is_mention,
        channel_id=task.external_id.split(":")[0] if task.source == "slack" and ":" in task.external_id else "",
    )

    rule_result = evaluate_rules(task.user, context)
    triage = triage_message(context, rule_result.matched_rules)

    task.rule_score = rule_result.score
    task.ai_score = triage["score"]
    task.ai_summary = triage["summary"]
    task.ai_reason = triage["reason"]
    task.is_actionable = triage["is_actionable"]
    task.matched_rules = rule_result.matched_rules
    task.noise_category = triage.get("noise_category", "")

    if not triage["is_actionable"]:
        task.final_score = min(rule_result.score + triage["score"], 100)
        if task.status not in ("done", "dismissed", "snoozed"):
            task.status = "filtered"
    else:
        task.final_score = min(rule_result.score + triage["score"], 100)
        if task.final_score >= settings.PRIORITY_THRESHOLD:
            if task.status == "filtered":
                task.status = "pending"
        elif task.status == "pending":
            task.status = "filtered"

    task.save()
