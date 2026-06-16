from django.contrib import admin

from .models import IntegrationAccount


@admin.register(IntegrationAccount)
class IntegrationAccountAdmin(admin.ModelAdmin):
    list_display = ("user", "provider", "external_user_id", "created_at")
    list_filter = ("provider",)
