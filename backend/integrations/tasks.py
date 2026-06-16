from celery import shared_task


@shared_task
def sync_gmail_for_user(user_id):
    from integrations.gmail import sync_gmail_account
    from integrations.models import IntegrationAccount

    try:
        account = IntegrationAccount.objects.get(user_id=user_id, provider="google")
    except IntegrationAccount.DoesNotExist:
        return
    sync_gmail_account(account)


@shared_task
def sync_all_gmail_accounts():
    from integrations.models import IntegrationAccount

    for account in IntegrationAccount.objects.filter(provider="google"):
        sync_gmail_for_user.delay(account.user_id)


@shared_task
def sync_slack_for_user(user_id):
    from integrations.models import IntegrationAccount
    from integrations.slack import sync_slack_account

    try:
        account = IntegrationAccount.objects.get(user_id=user_id, provider="slack")
    except IntegrationAccount.DoesNotExist:
        return
    sync_slack_account(account)


@shared_task
def sync_all_slack_accounts():
    from integrations.models import IntegrationAccount

    for account in IntegrationAccount.objects.filter(provider="slack"):
        sync_slack_for_user.delay(account.user_id)


@shared_task
def ingest_slack_message(integration_id, event):
    from integrations.models import IntegrationAccount
    from integrations.slack import ingest_slack_event

    try:
        account = IntegrationAccount.objects.get(id=integration_id)
    except IntegrationAccount.DoesNotExist:
        return
    ingest_slack_event(account, event)
