from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("app", "0006_remove_user_first_last_name"),
    ]

    operations = [
        migrations.AddField(
            model_name="videojob",
            name="email_sent",
            field=models.BooleanField(db_index=True, default=False),
        ),
        migrations.AddField(
            model_name="videojob",
            name="email_sent_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="videojob",
            name="email_error",
            field=models.CharField(blank=True, default="", max_length=300),
        ),
    ]
