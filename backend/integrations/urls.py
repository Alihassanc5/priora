from django.urls import path

from .views import (
    GoogleCallbackView,
    GoogleConnectView,
    GoogleDisconnectView,
    IntegrationListView,
    SlackCallbackView,
    SlackConnectView,
    SlackDisconnectView,
    SlackEventsView,
)

urlpatterns = [
    path("", IntegrationListView.as_view(), name="integration-list"),
    path("google/connect/", GoogleConnectView.as_view(), name="google-connect"),
    path("google/callback/", GoogleCallbackView.as_view(), name="google-callback"),
    path("google/disconnect/", GoogleDisconnectView.as_view(), name="google-disconnect"),
    path("slack/connect/", SlackConnectView.as_view(), name="slack-connect"),
    path("slack/callback/", SlackCallbackView.as_view(), name="slack-callback"),
    path("slack/disconnect/", SlackDisconnectView.as_view(), name="slack-disconnect"),
    path("slack/events/", SlackEventsView.as_view(), name="slack-events"),
]
