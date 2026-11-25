from django.urls import path

from . import views

app_name = "dashboard"

urlpatterns = [
    path("", views.overview, name="overview"),
    path("users/", views.users, name="users"),
    path("users/<int:pk>/toggle-active/", views.toggle_user_active, name="toggle_user_active"),
    path("users/<int:pk>/toggle-staff/", views.toggle_user_staff, name="toggle_user_staff"),
    path("posts/", views.posts, name="posts"),
    path("posts/<int:pk>/moderate/", views.moderate_post, name="moderate_post"),
    path("reports/", views.reports, name="reports"),
    path("reports/<int:pk>/resolve/", views.resolve_report, name="resolve_report"),
    path("groups/", views.groups, name="groups"),
    path("groups/<int:pk>/delete/", views.delete_group, name="delete_group"),
    path("pages/", views.pages, name="pages"),
    path("pages/<int:pk>/delete/", views.delete_page, name="delete_page"),
    path("settings/", views.settings_view, name="settings"),
]
