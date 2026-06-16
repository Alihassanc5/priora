from django.urls import path

from .views import TaskDetailView, TaskListView, TaskSyncGmailView, TaskSyncSlackView

urlpatterns = [
    path("", TaskListView.as_view(), name="task-list"),
    path("sync/gmail/", TaskSyncGmailView.as_view(), name="task-sync-gmail"),
    path("sync/slack/", TaskSyncSlackView.as_view(), name="task-sync-slack"),
    path("<int:pk>/", TaskDetailView.as_view(), name="task-detail"),
]
