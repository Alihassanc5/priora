from django.conf import settings
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView

from integrations.tasks import sync_gmail_for_user, sync_slack_for_user

from .models import TaskItem
from .serializers import TaskItemSerializer, TaskItemUpdateSerializer


class TaskListView(generics.ListAPIView):
    serializer_class = TaskItemSerializer

    def get_queryset(self):
        user = self.request.user
        qs = TaskItem.objects.filter(user=user)

        status_filter = self.request.query_params.get("status")
        source = self.request.query_params.get("source")
        show_filtered = self.request.query_params.get("show_filtered")

        if status_filter:
            qs = qs.filter(status=status_filter)
        elif show_filtered == "true":
            qs = qs.filter(status__in=["pending", "filtered"])
        else:
            user_settings = getattr(user, "settings", None)
            if user_settings and user_settings.show_filtered:
                qs = qs.filter(status__in=["pending", "filtered"])
            else:
                qs = qs.filter(status="pending", is_actionable=True).filter(
                    final_score__gte=settings.PRIORITY_THRESHOLD
                )

        if source:
            qs = qs.filter(source=source)

        ordering = self.request.query_params.get("ordering", "-final_score")
        if ordering.lstrip("-") in ("final_score", "received_at", "created_at"):
            qs = qs.order_by(ordering)

        return qs


class TaskDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = TaskItemSerializer

    def get_queryset(self):
        return TaskItem.objects.filter(user=self.request.user)

    def get_serializer_class(self):
        if self.request.method in ("PATCH", "PUT"):
            return TaskItemUpdateSerializer
        return TaskItemSerializer

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        serializer = TaskItemUpdateSerializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)

        status_value = serializer.validated_data.get("status")
        snooze_until = serializer.validated_data.get("snooze_until")

        if status_value == "snoozed" and snooze_until:
            instance.snooze_until = snooze_until
        elif status_value and status_value != "snoozed":
            instance.snooze_until = None

        if status_value:
            instance.status = status_value

        instance.save()
        return Response(TaskItemSerializer(instance).data)


class TaskSyncGmailView(APIView):
    def post(self, request):
        sync_gmail_for_user.delay(request.user.id)
        return Response({"detail": "Gmail sync started."}, status=status.HTTP_202_ACCEPTED)


class TaskSyncSlackView(APIView):
    def post(self, request):
        sync_slack_for_user.delay(request.user.id)
        return Response({"detail": "Slack sync started."}, status=status.HTTP_202_ACCEPTED)
