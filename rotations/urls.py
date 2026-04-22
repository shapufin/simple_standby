from django.urls import path

from . import views

app_name = "rotations"

urlpatterns = [
    path("", views.public_board, name="public-board"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("api/rotation/current/", views.rotation_api, name="rotation-api"),
    path("api/entry/<int:entry_id>/delete/", views.delete_entry, name="delete-entry"),
]
