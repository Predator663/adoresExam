from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("accounts", "0005_accent")]
    operations = [
        migrations.AddField(
            model_name="user", name="gender",
            field=models.CharField(blank=True, choices=[("female", "Female"), ("male", "Male"), ("other", "Other")], default="", max_length=6),
        )
    ]
