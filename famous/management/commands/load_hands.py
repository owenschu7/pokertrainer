from django.core.management.base import BaseCommand

from famous.hand_list import load_hands
from famous.models import FamousHand, HandAction, HandPlayer


class Command(BaseCommand):
    help = 'Create or update the famous hands defined in famous/hand_list.py'

    def handle(self, *args, **options):
        load_hands(FamousHand, HandPlayer, HandAction)
        self.stdout.write(self.style.SUCCESS('Famous hands loaded.'))
