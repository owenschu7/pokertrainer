from django.db import migrations

from famous.hand_list import load_hands


def seed(apps, schema_editor):
    load_hands(
        apps.get_model('famous', 'FamousHand'),
        apps.get_model('famous', 'HandPlayer'),
        apps.get_model('famous', 'HandAction'),
    )


class Migration(migrations.Migration):

    dependencies = [
        ('famous', '0002_remove_famoushand_ante'),
    ]

    operations = [
        migrations.RunPython(seed, migrations.RunPython.noop),
    ]
