from django.conf import settings
from django.db import migrations


def apply_priority_threshold_to_status(apps, schema_editor):
    TaskItem = apps.get_model("tasks", "TaskItem")
    threshold = getattr(settings, "PRIORITY_THRESHOLD", 35)
    TaskItem.objects.filter(is_actionable=True, status="pending").filter(
        final_score__lt=threshold
    ).update(status="filtered")


class Migration(migrations.Migration):
    dependencies = [
        ("tasks", "0002_promote_actionable_filtered_tasks"),
    ]

    operations = [
        migrations.RunPython(apply_priority_threshold_to_status, migrations.RunPython.noop),
    ]
