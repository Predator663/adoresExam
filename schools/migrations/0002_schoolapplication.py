import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("schools", "0001_initial")]

    operations = [
        migrations.CreateModel(
            name="SchoolApplication",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("reference", models.CharField(max_length=12, unique=True)),
                ("status", models.CharField(choices=[("pending", "Waiting for approval"), ("info_needed", "More information needed"), ("approved", "Approved, being set up"), ("provisioning", "Being set up"), ("active", "Active"), ("rejected", "Rejected"), ("failed", "Set-up failed")], db_index=True, default="pending", max_length=14)),
                ("school_name", models.CharField(max_length=200)),
                ("short_name", models.CharField(blank=True, default="", max_length=40)),
                ("school_type", models.CharField(blank=True, default="", max_length=60)),
                ("country", models.CharField(blank=True, default="", max_length=60)),
                ("region", models.CharField(blank=True, default="", max_length=80)),
                ("address", models.CharField(blank=True, default="", max_length=200)),
                ("contact_name", models.CharField(max_length=120)),
                ("contact_role", models.CharField(blank=True, default="", max_length=80)),
                ("email", models.CharField(db_index=True, max_length=120)),
                ("phone", models.CharField(blank=True, default="", max_length=40)),
                ("expected_students", models.PositiveIntegerField(default=0)),
                ("levels", models.CharField(blank=True, default="", max_length=200)),
                ("requested_domain", models.CharField(blank=True, default="", max_length=253)),
                ("message", models.TextField(blank=True, default="")),
                ("reply", models.TextField(blank=True, default="")),
                ("decision_note", models.TextField(blank=True, default="")),
                ("approved_domain", models.CharField(blank=True, default="", max_length=253)),
                ("approved_schema", models.CharField(blank=True, default="", max_length=63)),
                ("error", models.TextField(blank=True, default="")),
                ("handoff_username", models.CharField(blank=True, default="", max_length=60)),
                ("handoff_password", models.CharField(blank=True, default="", max_length=60)),
                ("emailed_at", models.DateTimeField(blank=True, null=True)),
                ("submitted_ip", models.CharField(blank=True, default="", max_length=45)),
                ("submitted_at", models.DateTimeField(auto_now_add=True)),
                ("decided_at", models.DateTimeField(blank=True, null=True)),
                ("decided_by", models.CharField(blank=True, default="", max_length=80)),
                ("school", models.OneToOneField(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="application", to="schools.school")),
            ],
            options={"ordering": ["-submitted_at"]},
        ),
    ]
