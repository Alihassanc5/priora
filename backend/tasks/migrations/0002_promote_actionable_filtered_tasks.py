from django.db import migrations


def promote_actionable_filtered_tasks(apps, schema_editor):
    TaskItem = apps.get_model("tasks", "TaskItem")
    TaskItem.objects.filter(is_actionable=True, status="filtered").update(status="pending")


class Migration(migrations.Migration):
    dependencies = [
        ("tasks", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(promote_actionable_filtered_tasks, migrations.RunPython.noop),
    ]
