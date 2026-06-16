from django.db import models
from django.utils import timezone

from accounts.crypto import decrypt_value, encrypt_value
from accounts.models import User


class IntegrationAccount(models.Model):
    PROVIDER_CHOICES = [
        ("google", "Google"),
        ("slack", "Slack"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="integrations")
    provider = models.CharField(max_length=10, choices=PROVIDER_CHOICES)
    access_token_encrypted = models.TextField(blank=True)
    refresh_token_encrypted = models.TextField(blank=True)
    user_access_token_encrypted = models.TextField(blank=True)
    token_expires_at = models.DateTimeField(null=True, blank=True)
    external_user_id = models.CharField(max_length=255, blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = [("user", "provider")]

    def __str__(self):
        return f"{self.user.email} - {self.provider}"

    @property
    def access_token(self):
        return decrypt_value(self.access_token_encrypted)

    @access_token.setter
    def access_token(self, value):
        self.access_token_encrypted = encrypt_value(value)

    @property
    def refresh_token(self):
        return decrypt_value(self.refresh_token_encrypted)

    @refresh_token.setter
    def refresh_token(self, value):
        self.refresh_token_encrypted = encrypt_value(value or "")

    @property
    def user_access_token(self):
        return decrypt_value(self.user_access_token_encrypted)

    @user_access_token.setter
    def user_access_token(self, value):
        self.user_access_token_encrypted = encrypt_value(value or "")

    def has_slack_user_token(self):
        return bool(self.user_access_token)

    def is_token_expired(self):
        if not self.token_expires_at:
            return False
        return timezone.now() >= self.token_expires_at
