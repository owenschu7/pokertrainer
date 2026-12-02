from django.contrib import admin
from .models import Puzzle, PuzzleAttempt

# Register your models here.
# these are for viewing created puzzles in /admin/
admin.site.register(Puzzle)
admin.site.register(PuzzleAttempt)

