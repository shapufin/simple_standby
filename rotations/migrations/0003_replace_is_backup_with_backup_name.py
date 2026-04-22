# Generated migration to replace is_backup with backup_name

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("rotations", "0002_update_entry_fields_for_numbers_and_backup_flag"),
    ]

    operations = [
        # Add backup_name field
        migrations.AddField(
            model_name="standbyrotationentry",
            name="backup_name",
            field=models.CharField(blank=True, max_length=120, help_text="Name of backup person"),
        ),

        # Remove is_backup field
        migrations.RemoveField(
            model_name="standbyrotationentry",
            name="is_backup",
        ),
    ]
