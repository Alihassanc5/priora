from django.contrib import admin

from .models import PriorityRule


@admin.register(PriorityRule)
class PriorityRuleAdmin(admin.ModelAdmin):
    list_display = ("user", "rule_type", "match_value", "priority_boost", "is_active")
    list_filter = ("rule_type", "is_active")
