from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('schedule', '0011_studygroup_enrollment_year'),
    ]

    operations = [
        migrations.AddField(
            model_name='profile',
            name='totp_key',
            field=models.TextField(blank=True, null=True, verbose_name='Ключ TOTP'),
        ),
    ]
