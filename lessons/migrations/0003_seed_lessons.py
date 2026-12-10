from django.db import migrations

from lessons.lesson_list import load_lessons


def seed(apps, schema_editor):
    load_lessons(apps.get_model('lessons', 'Lesson'))


class Migration(migrations.Migration):

    dependencies = [
        ('lessons', '0002_lesson_delete_article'),
    ]

    operations = [
        migrations.RunPython(seed, migrations.RunPython.noop),
    ]
