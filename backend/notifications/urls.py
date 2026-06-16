from django.urls import path

from .views import PushSubscribeView, PushUnsubscribeView, VapidPublicKeyView

urlpatterns = [
    path("push/vapid-public-key/", VapidPublicKeyView.as_view(), name="vapid-public-key"),
    path("push/subscribe/", PushSubscribeView.as_view(), name="push-subscribe"),
    path("push/unsubscribe/", PushUnsubscribeView.as_view(), name="push-unsubscribe"),
]
