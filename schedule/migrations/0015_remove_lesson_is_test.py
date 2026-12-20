from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('schedule', '0014_remove_studygroup_parent_remove_studygroup_subgroup_number_remove_studygroup_type'),
    ]

    operations = [
        migrations.RemoveField(
            model_name='lesson',
            name='is_test',
        ),
    ]
