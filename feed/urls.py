from django.urls import path

from . import views

app_name = "feed"

urlpatterns = [
    path("", views.home, name="home"),
    path("explore/", views.explore, name="explore"),
    path("reels/", views.reels, name="reels"),
    path("saved/", views.saved_posts, name="saved"),
    path("create/", views.create_post, name="create_post"),
    path("p/<int:pk>/", views.post_detail, name="post_detail"),
    path("p/<int:pk>/edit/", views.edit_post, name="edit_post"),
    path("p/<int:pk>/delete/", views.delete_post, name="delete_post"),
    path("p/<int:pk>/react/", views.react, name="react"),
    path("p/<int:pk>/comment/", views.add_comment, name="add_comment"),
    path("p/<int:pk>/save/", views.toggle_save, name="toggle_save"),
    path("p/<int:pk>/share/", views.share_post, name="share_post"),
    path("p/<int:pk>/report/", views.report_post, name="report_post"),
    path("comment/<int:pk>/delete/", views.delete_comment, name="delete_comment"),
    path("tag/<str:name>/", views.hashtag_feed, name="hashtag"),
]
