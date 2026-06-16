from django.db import models

from accounts.models import User


class PriorityRule(models.Model):
    RULE_TYPE_CHOICES = [
        ("gmail_sender", "Gmail Sender"),
        ("gmail_domain", "Gmail Domain"),
        ("slack_direct_mention", "Slack Direct Mention"),
        ("slack_dm", "Slack DM"),
        ("slack_channel", "Slack Channel"),
        ("slack_user", "Slack User"),
        ("keyword", "Keyword"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="priority_rules")
    rule_type = models.CharField(max_length=30, choices=RULE_TYPE_CHOICES)
    match_value = models.CharField(max_length=255, blank=True)
    priority_boost = models.IntegerField(default=10)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-priority_boost"]

    def __str__(self):
        return f"{self.rule_type}: {self.match_value or '*'} (+{self.priority_boost})"
