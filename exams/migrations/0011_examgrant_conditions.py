import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    """Conditions on a retake permission: opens at, expires at, own duration, number of sittings; and a record of when it was used or taken back."""

    dependencies = [("exams", "0010_exam_allow_review"), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]

    operations = [
        migrations.AddField(model_name="examgrant", name="available_from", field=models.DateTimeField(blank=True, null=True)),
        migrations.AddField(model_name="examgrant", name="expires_at", field=models.DateTimeField(blank=True, null=True)),
        migrations.AddField(model_name="examgrant", name="duration_minutes", field=models.PositiveIntegerField(blank=True, null=True)),
        migrations.AddField(model_name="examgrant", name="attempts_allowed", field=models.PositiveSmallIntegerField(default=1)),
        migrations.AddField(model_name="examgrant", name="uses", field=models.PositiveSmallIntegerField(default=0)),
        migrations.AddField(model_name="examgrant", name="used_at", field=models.DateTimeField(blank=True, null=True)),
        migrations.AddField(model_name="examgrant", name="revoked_at", field=models.DateTimeField(blank=True, null=True)),
        migrations.AddField(
            model_name="examgrant", name="revoked_by",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="+", to=settings.AUTH_USER_MODEL),
        ),
    ]
