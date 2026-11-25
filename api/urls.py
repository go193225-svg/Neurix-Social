from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("posts", views.PostViewSet, basename="post")
router.register("users", views.UserViewSet, basename="user")
router.register("stories", views.StoryViewSet, basename="story")
router.register("conversations", views.ConversationViewSet, basename="conversation")
router.register("groups", views.GroupViewSet, basename="group")
router.register("pages", views.PageViewSet, basename="page")

urlpatterns = [
    path("health/", views.health, name="health"),
    path("me/", views.me, name="me"),
    path("", include(router.urls)),
]
