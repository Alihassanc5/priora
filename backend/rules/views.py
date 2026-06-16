from rest_framework import viewsets

from .models import PriorityRule
from .serializers import PriorityRuleSerializer


class PriorityRuleViewSet(viewsets.ModelViewSet):
    serializer_class = PriorityRuleSerializer

    def get_queryset(self):
        return PriorityRule.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        rule = serializer.save(user=self.request.user)
        from rules.tasks import rescore_user_tasks

        rescore_user_tasks.delay(self.request.user.id)

    def perform_update(self, serializer):
        serializer.save()
        from rules.tasks import rescore_user_tasks

        rescore_user_tasks.delay(self.request.user.id)

    def perform_destroy(self, instance):
        user_id = instance.user_id
        instance.delete()
        from rules.tasks import rescore_user_tasks

        rescore_user_tasks.delay(user_id)
