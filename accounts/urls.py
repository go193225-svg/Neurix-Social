
from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("", views.landing, name="landing"),
    path("register/", views.register, name="register"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("verify/<uuid:token>/", views.verify_email, name="verify_email"),
    path("verify/resend/", views.resend_verification, name="resend_verification"),

    # Account Settings
    path("settings/", views.settings_view, name="settings"),
    path("settings/password/", views.password_change_view, name="password_change"),
    path("settings/privacy/", views.toggle_privacy, name="toggle_privacy"),
    path("settings/delete/", views.delete_account, name="delete_account"),

    # Profile
    path("profile/edit/", views.edit_profile, name="edit_profile"),
    path("u/<str:username>/", views.profile_view, name="profile"),

    # Password Reset
    path("password-reset/", views.CustomPasswordResetView.as_view(), name="password_reset"),
    path("password-reset/done/", views.CustomPasswordResetDoneView.as_view(), name="password_reset_done"),
    path(
        "password-reset/<uidb64>/<token>/",
        views.CustomPasswordResetConfirmView.as_view(),
        name="password_reset_confirm",
    ),
    path(
        "password-reset/complete/",
        views.CustomPasswordResetCompleteView.as_view(),
        name="password_reset_complete",
    ),
]
