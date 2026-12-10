from django.core.management.base import BaseCommand

from lessons.lesson_list import load_lessons
from lessons.models import Lesson


class Command(BaseCommand):
    help = 'Create or update lessons from lessons/content/*.html'

    def handle(self, *args, **options):
        load_lessons(Lesson)
        self.stdout.write(self.style.SUCCESS('Lessons loaded.'))
