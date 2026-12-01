import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('schedule', '0012_profile_totp_key'),
    ]

    operations = [
        migrations.AlterField(
            model_name='workload',
            name='subject',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='workloads', to='schedule.subject', verbose_name='Дисциплина'),
        ),
    ]
