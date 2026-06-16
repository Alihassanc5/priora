from rest_framework import serializers

from .models import IntegrationAccount


class IntegrationAccountSerializer(serializers.ModelSerializer):
    email = serializers.SerializerMethodField()
    team_name = serializers.SerializerMethodField()
    slack_user_ready = serializers.SerializerMethodField()

    class Meta:
        model = IntegrationAccount
        fields = (
            "id",
            "provider",
            "external_user_id",
            "metadata",
            "email",
            "team_name",
            "slack_user_ready",
            "created_at",
        )
        read_only_fields = fields

    def get_email(self, obj):
        if obj.provider == "google":
            return obj.metadata.get("email", "")
        return ""

    def get_team_name(self, obj):
        if obj.provider == "slack":
            return obj.metadata.get("team_name", "")
        return ""

    def get_slack_user_ready(self, obj):
        if obj.provider == "slack":
            return obj.has_slack_user_token()
        return False
