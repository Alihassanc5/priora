from celery import shared_task


@shared_task
def rescore_user_tasks(user_id):
    from accounts.models import User
    from tasks.models import TaskItem
    from tasks.pipeline import rescore_task

    user = User.objects.get(id=user_id)
    tasks = TaskItem.objects.filter(user=user).exclude(status="done")
    for task in tasks:
        rescore_task(task.id)
