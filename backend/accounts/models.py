from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    email = models.EmailField(unique=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username"]

    def __str__(self):
        return self.email


class UserSettings(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="settings")
    reminder_interval_hours = models.PositiveIntegerField(default=4)
    daily_digest_hour = models.PositiveIntegerField(default=9)
    push_enabled = models.BooleanField(default=True)
    show_filtered = models.BooleanField(default=False)

    def __str__(self):
        return f"Settings for {self.user.email}"
