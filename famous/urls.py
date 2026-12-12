from django.urls import path

from . import views

urlpatterns = [
    # /famous/           -> the list of hands, each with a play button
    path("", views.famous_home_view, name="famous"),
    # /famous/<id>/      -> the replay, stepped with ?step=N
    path("<int:hand_id>/", views.famous_hand_detail, name="famous_hand_detail"),
]
