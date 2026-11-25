from django.urls import path

from . import views

app_name = "stories"

urlpatterns = [
    path("create/", views.create_story, name="create"),
    path("bar/", views.story_bar, name="bar"),
    path("<int:pk>/", views.view_story, name="view"),
    path("<int:pk>/react/", views.react_story, name="react"),
    path("<int:pk>/viewers/", views.story_viewers, name="viewers"),
    path("<int:pk>/delete/", views.delete_story, name="delete"),
]
