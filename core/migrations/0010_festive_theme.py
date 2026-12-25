from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("core", "0009_school_regional")]
    operations = [migrations.AddField("schoolsettings", "festive_theme", models.CharField(default="off", max_length=10))]
