from rest_framework import serializers

from .models import PriorityRule


class PriorityRuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = PriorityRule
        fields = (
            "id",
            "rule_type",
            "match_value",
            "priority_boost",
            "is_active",
            "created_at",
        )
        read_only_fields = ("id", "created_at")
