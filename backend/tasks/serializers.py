from rest_framework import serializers

from .models import TaskItem


class TaskItemSerializer(serializers.ModelSerializer):
    is_in_inbox = serializers.BooleanField(read_only=True)

    class Meta:
        model = TaskItem
        fields = (
            "id",
            "source",
            "external_id",
            "title",
            "body",
            "sender_name",
            "sender_id",
            "thread_url",
            "received_at",
            "rule_score",
            "ai_score",
            "final_score",
            "ai_summary",
            "ai_reason",
            "is_actionable",
            "matched_rules",
            "noise_category",
            "status",
            "snooze_until",
            "last_reminded_at",
            "is_in_inbox",
            "created_at",
        )
        read_only_fields = (
            "id",
            "source",
            "external_id",
            "title",
            "body",
            "sender_name",
            "sender_id",
            "thread_url",
            "received_at",
            "rule_score",
            "ai_score",
            "final_score",
            "ai_summary",
            "ai_reason",
            "is_actionable",
            "matched_rules",
            "noise_category",
            "last_reminded_at",
            "is_in_inbox",
            "created_at",
        )


class TaskItemUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = TaskItem
        fields = ("status", "snooze_until")
