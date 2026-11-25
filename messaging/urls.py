from django.urls import path

from . import views

app_name = "messaging"

urlpatterns = [
    path("", views.inbox, name="inbox"),
    path("new/<str:username>/", views.start_direct, name="start_direct"),
    path("group/new/", views.create_group, name="create_group"),
    path("search/", views.search_conversations, name="search"),
    path("<int:pk>/", views.conversation, name="conversation"),
    path("<int:pk>/send/", views.send_message, name="send"),
    path("message/<int:pk>/edit/", views.edit_message, name="edit_message"),
    path("message/<int:pk>/delete/", views.delete_message, name="delete_message"),
]
