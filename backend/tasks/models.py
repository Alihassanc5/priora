from django.conf import settings
from django.db import models
from django.utils import timezone

from accounts.models import User


class TaskItem(models.Model):
    SOURCE_CHOICES = [
        ("gmail", "Gmail"),
        ("slack", "Slack"),
    ]
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("done", "Done"),
        ("snoozed", "Snoozed"),
        ("dismissed", "Dismissed"),
        ("filtered", "Filtered"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="tasks")
    source = models.CharField(max_length=10, choices=SOURCE_CHOICES)
    external_id = models.CharField(max_length=255)
    title = models.CharField(max_length=500)
    body = models.TextField(blank=True)
    sender_name = models.CharField(max_length=255, blank=True)
    sender_id = models.CharField(max_length=255, blank=True)
    thread_url = models.URLField(blank=True)
    received_at = models.DateTimeField(default=timezone.now)

    rule_score = models.IntegerField(default=0)
    ai_score = models.IntegerField(default=0)
    final_score = models.IntegerField(default=0)
    ai_summary = models.TextField(blank=True)
    ai_reason = models.TextField(blank=True)
    is_actionable = models.BooleanField(default=False)
    matched_rules = models.JSONField(default=list, blank=True)
    noise_category = models.CharField(max_length=50, blank=True)

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    snooze_until = models.DateTimeField(null=True, blank=True)
    last_reminded_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = [("user", "source", "external_id")]
        ordering = ["-final_score", "-received_at"]
        indexes = [
            models.Index(fields=["user", "status", "-final_score"]),
            models.Index(fields=["user", "source"]),
        ]

    def __str__(self):
        return f"[{self.source}] {self.title[:50]}"

    @property
    def is_in_inbox(self):
        return (
            self.status == "pending"
            and self.is_actionable
            and self.final_score >= settings.PRIORITY_THRESHOLD
        )
