# Generated migration to update entry fields for separate number fields and backup flag

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("rotations", "0001_initial"),
    ]

    operations = [
        # Add is_backup field first
        migrations.AddField(
            model_name="standbyrotationentry",
            name="is_backup",
            field=models.BooleanField(
                default=False,
                help_text="Check if this person serves as backup"
            ),
        ),

        # Rename 'number' to 'primary_number' (this contains the actual numbers like "101")
        migrations.RenameField(
            model_name="standbyrotationentry",
            old_name="number",
            new_name="primary_number",
        ),

        # Rename 'backup_call' to 'backup_number' (this will now hold backup numbers)
        migrations.RenameField(
            model_name="standbyrotationentry",
            old_name="backup_call",
            new_name="backup_number",
        ),

        # Remove the old 'primary_call' field (we don't need this text field anymore)
        migrations.RemoveField(
            model_name="standbyrotationentry",
            name="primary_call",
        ),

        # Alter primary_number to allow blank values
        migrations.AlterField(
            model_name="standbyrotationentry",
            name="primary_number",
            field=models.CharField(blank=True, max_length=32),
        ),

        # Alter backup_number to allow blank values
        migrations.AlterField(
            model_name="standbyrotationentry",
            name="backup_number",
            field=models.CharField(blank=True, max_length=32),
        ),
    ]
