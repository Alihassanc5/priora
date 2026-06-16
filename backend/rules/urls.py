from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import PriorityRuleViewSet

router = DefaultRouter()
router.register("", PriorityRuleViewSet, basename="priority-rule")

urlpatterns = [
    path("", include(router.urls)),
]
