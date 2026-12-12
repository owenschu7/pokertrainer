from django.urls import path

from . import views

urlpatterns = [
    path("", views.trainer_home_view, name="trainer"),
    # path for creating a new puzzle, button calls this in trainer_home.html
    path("play/new/", views.generate_and_play_puzzle, name="generate_puzzle"),
    # (claude)
    # the user's stats dashboard: totals plus every game they have played
    path("stats/", views.stats_view, name="stats"),
    # route to a puzzle. a user can create a new puzzle, or play a puzzle
    # created by someone else (probably by viewing their users home page)
    path("trainer/<int:puzzle_id>/", views.view_puzzle, name="view_puzzle"),

    path('scoreboard/', views.scoreboard_view, name='scoreboard'),
]
