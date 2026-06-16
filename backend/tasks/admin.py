from django.contrib import admin

from .models import TaskItem


@admin.register(TaskItem)
class TaskItemAdmin(admin.ModelAdmin):
    list_display = ("title", "user", "source", "final_score", "status", "is_actionable")
    list_filter = ("source", "status", "is_actionable")
    search_fields = ("title", "body", "sender_name")
