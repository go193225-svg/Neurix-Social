from django.urls import path

from . import views

app_name = "social"

urlpatterns = [
    path("friends/", views.friends_page, name="friends"),
    path("request/<str:username>/", views.send_request, name="send_request"),
    path("request/<int:pk>/<str:action>/", views.respond_request, name="respond_request"),
    path("request/<int:pk>/cancel/", views.cancel_request, name="cancel_request"),
    path("unfriend/<str:username>/", views.remove_friend, name="remove_friend"),
    path("follow/<str:username>/", views.follow, name="follow"),
    path("followers/<str:username>/", views.followers_list, name="followers"),
    path("following/<str:username>/", views.following_list, name="following"),
    path("suggestions/", views.suggestions, name="suggestions"),
    path("block/<str:username>/", views.block_user, name="block"),
    path("unblock/<str:username>/", views.unblock_user, name="unblock"),
    path("blocked/", views.blocked_list, name="blocked"),
    path("search/", views.search, name="search"),
]
