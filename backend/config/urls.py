from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auth/", include("accounts.urls")),
    path("api/integrations/", include("integrations.urls")),
    path("api/tasks/", include("tasks.urls")),
    path("api/rules/", include("rules.urls")),
    path("api/settings/", include("accounts.settings_urls")),
    path("api/notifications/", include("notifications.urls")),
]
