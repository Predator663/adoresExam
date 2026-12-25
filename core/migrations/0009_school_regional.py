from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("core", "0008_screen_protection")]
    operations = [
        migrations.AddField(model_name="schoolsettings", name="timezone", field=models.CharField(default="Africa/Dar_es_Salaam", max_length=40)),
        migrations.AddField(model_name="schoolsettings", name="phone_dial", field=models.CharField(default="255", max_length=4)),
        migrations.AddField(model_name="schoolsettings", name="level_label", field=models.CharField(default="Form", max_length=20)),
        migrations.AddField(model_name="schoolsettings", name="level_max", field=models.PositiveSmallIntegerField(default=4)),
        migrations.AlterField(model_name="schoolsettings", name="school_name", field=models.CharField(default="My School", max_length=200)),
    ]
