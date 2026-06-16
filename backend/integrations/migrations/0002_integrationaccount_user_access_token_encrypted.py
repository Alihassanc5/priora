from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("integrations", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="integrationaccount",
            name="user_access_token_encrypted",
            field=models.TextField(blank=True),
        ),
    ]
