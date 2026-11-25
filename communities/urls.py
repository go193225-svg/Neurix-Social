from django.urls import path

from . import views

app_name = "communities"

urlpatterns = [
    path("groups/", views.group_list, name="groups"),
    path("groups/new/", views.group_create, name="group_create"),
    path("groups/<slug:slug>/", views.group_detail, name="group_detail"),
    path("groups/<slug:slug>/join/", views.group_join, name="group_join"),
    path("groups/<slug:slug>/leave/", views.group_leave, name="group_leave"),
    path("groups/<slug:slug>/post/", views.group_post, name="group_post"),
    path("groups/<slug:slug>/post/<int:pk>/delete/", views.group_delete_post, name="group_delete_post"),
    path("groups/<slug:slug>/remove/<int:user_id>/", views.group_remove_member, name="group_remove_member"),
    path("pages/", views.page_list, name="pages"),
    path("pages/new/", views.page_create, name="page_create"),
    path("pages/<slug:slug>/", views.page_detail, name="page_detail"),
    path("pages/<slug:slug>/follow/", views.page_follow, name="page_follow"),
    path("pages/<slug:slug>/post/", views.page_post, name="page_post"),
    path("pages/<slug:slug>/post/<int:pk>/delete/", views.page_delete_post, name="page_delete_post"),
    path("pages/<slug:slug>/insights/", views.page_insights, name="page_insights"),
]
