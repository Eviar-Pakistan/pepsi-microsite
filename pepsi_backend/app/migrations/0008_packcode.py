from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("app", "0007_videojob_email_fields"),
    ]

    operations = [
        migrations.CreateModel(
            name="PackCode",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("code", models.CharField(db_index=True, max_length=5, unique=True)),
                ("is_used", models.BooleanField(db_index=True, default=False)),
                ("used_at", models.DateTimeField(blank=True, null=True)),
                ("order_id", models.CharField(blank=True, db_index=True, default="", max_length=42)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "used_by",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="redeemed_pack_codes",
                        to="app.user",
                    ),
                ),
            ],
        ),
        migrations.AddIndex(
            model_name="packcode",
            index=models.Index(fields=["code", "is_used"], name="packcode_code_used_idx"),
        ),
    ]
