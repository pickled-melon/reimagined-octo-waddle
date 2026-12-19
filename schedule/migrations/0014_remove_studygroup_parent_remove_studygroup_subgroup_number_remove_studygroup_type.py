from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('schedule', '0013_alter_workload_subject'),
    ]

    operations = [
        migrations.RemoveField(
            model_name='studygroup',
            name='parent',
        ),
        migrations.RemoveField(
            model_name='studygroup',
            name='subgroup_number',
        ),
        migrations.RemoveField(
            model_name='studygroup',
            name='type',
        ),
    ]
