
from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.views import (
    PasswordResetCompleteView,
    PasswordResetConfirmView,
    PasswordResetDoneView,
    PasswordResetView,
)
from django.core.mail import send_mail
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.decorators.http import require_POST

from feed.models import Post
from social.models import FriendRequest, Friendship

from .forms import LoginForm, ProfileForm, RegisterForm
from .models import Block, EmailVerificationToken, Follow, Profile, User


def landing(request):
    if request.user.is_authenticated:
        return redirect("feed:home")
    return render(request, "accounts/landing.html")


def register(request):
    if request.user.is_authenticated:
        return redirect("feed:home")

    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            token = EmailVerificationToken.objects.create(user=user)

            verify_url = request.build_absolute_uri(
                reverse_lazy("accounts:verify_email", args=[str(token.token)])
            )

            try:
                send_mail(
                    "Verify your NEURIX Social account",
                    f"Welcome to NEURIX Social!\n\nVerify your email:\n{verify_url}\n\n"
                    "Connect. Share. Discover.",
                    None,
                    [user.email],
                    fail_silently=True,
                )
            except Exception:
                pass

            login(request, user)
            messages.success(
                request,
                "Welcome to NEURIX Social! Check your email to verify your address.",
            )
            return redirect("feed:home")

        messages.error(request, "Please fix the errors below.")
    else:
        form = RegisterForm()

    return render(request, "accounts/register.html", {"form": form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect("feed:home")

    form = LoginForm(request, data=request.POST or None)

    if request.method == "POST":
        if form.is_valid():
            login(request, form.get_user())
            messages.success(request, f"Welcome back, {form.get_user().display}!")
            nxt = request.GET.get("next")
            return redirect(nxt or "feed:home")

        messages.error(request, "Invalid username or password.")

    return render(request, "accounts/login.html", {"form": form})


@require_POST
def logout_view(request):
    logout(request)
    messages.info(request, "You have been signed out.")
    return redirect("accounts:landing")


def verify_email(request, token):
    record = EmailVerificationToken.objects.filter(token=token).first()

    if not record or not record.is_valid():
        messages.error(request, "This verification link is invalid or has expired.")
        return redirect("accounts:landing")

    record.used = True
    record.save(update_fields=["used"])

    record.user.email_verified = True
    record.user.save(update_fields=["email_verified"])

    messages.success(request, "Your email is verified. Welcome aboard!")

    return redirect(
        "feed:home" if request.user.is_authenticated else "accounts:login"
    )


def resend_verification(request):
    if not request.user.is_authenticated:
        return redirect("accounts:login")

    if request.user.email_verified:
        messages.info(request, "Your email is already verified.")
        return redirect("accounts:profile", username=request.user.username)

    token = EmailVerificationToken.objects.create(user=request.user)

    url = request.build_absolute_uri(
        reverse_lazy("accounts:verify_email", args=[str(token.token)])
    )

    send_mail(
        "Verify your NEURIX Social account",
        f"Verify your email:\n{url}",
        None,
        [request.user.email],
        fail_silently=True,
    )

    messages.success(request, "Verification email sent.")

    return redirect("accounts:profile", username=request.user.username)


def profile_view(request, username):
    user = get_object_or_404(
        User.objects.select_related("profile"),
        username=username,
    )

    profile = user.profile
    is_self = request.user.is_authenticated and request.user.pk == user.pk

    blocked = False

    if request.user.is_authenticated and not is_self:
        blocked = Block.objects.filter(
            Q(blocker=request.user, blocked=user)
            | Q(blocker=user, blocked=request.user)
        ).exists()

    is_following = (
        request.user.is_authenticated
        and Follow.objects.filter(
            follower=request.user,
            following=user,
        ).exists()
    )

    friend_status = None

    if request.user.is_authenticated and not is_self:
        fr = FriendRequest.objects.filter(
            Q(sender=request.user, receiver=user)
            | Q(sender=user, receiver=request.user)
        ).first()

        if fr:
            friend_status = fr.status
        elif Friendship.are_friends(request.user, user):
            friend_status = "friends"

    can_view = (
        is_self
        or not profile.is_private
        or is_following
        or friend_status == "friends"
    )

    posts = Post.objects.none()

    if can_view and not blocked:
        posts = (
            Post.objects.filter(author=user, is_deleted=False)
            .select_related("author__profile")
            .prefetch_related("media", "reactions", "comments")
            .order_by("-created_at")
        )

    context = {
        "profile_user": user,
        "profile": profile,
        "is_self": is_self,
        "posts": posts,
        "can_view": can_view,
        "blocked": blocked,
        "is_following": is_following,
        "friend_status": friend_status,
        "followers_count": Follow.objects.filter(following=user).count(),
        "following_count": Follow.objects.filter(follower=user).count(),
        "friends_count": Friendship.friends_of(user).count(),
        "post_count": Post.objects.filter(
            author=user,
            is_deleted=False,
        ).count(),
    }

    return render(request, "accounts/profile.html", context)


@login_required
def edit_profile(request):
    profile, _ = Profile.objects.get_or_create(user=request.user)

    if request.method == "POST":
        form = ProfileForm(
            request.POST,
            request.FILES,
            instance=profile,
        )

        if form.is_valid():
            form.save()
            messages.success(request, "Profile updated.")
            return redirect(
                "accounts:profile",
                username=request.user.username,
            )

        messages.error(request, "Please correct the errors below.")
    else:
        form = ProfileForm(instance=profile)

    return render(
        request,
        "accounts/edit_profile.html",
        {"form": form, "profile": profile},
    )


@login_required
def password_change_view(request):
    if request.method == "POST":
        form = PasswordChangeForm(
            user=request.user,
            data=request.POST,
        )

        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)

            messages.success(
                request,
                "Your password has been changed successfully.",
            )

            return redirect("accounts:settings")

        messages.error(request, "Please correct the password errors below.")
    else:
        form = PasswordChangeForm(user=request.user)

    return render(
        request,
        "accounts/password_change.html",
        {"form": form},
    )


@login_required
@require_POST
def delete_account(request):
    password = request.POST.get("password", "")

    if not request.user.check_password(password):
        messages.error(request, "Incorrect password. Account not deleted.")
        return redirect("accounts:settings")

    if request.user.is_owner:
        messages.error(
            request,
            "The platform owner account cannot be deleted.",
        )
        return redirect("accounts:settings")

    user = request.user
    logout(request)
    user.delete()

    messages.success(
        request,
        "Your account has been permanently deleted.",
    )

    return redirect("accounts:landing")


@login_required
def settings_view(request):
    return render(request, "accounts/settings.html")


@login_required
@require_POST
def toggle_privacy(request):
    profile = request.user.profile
    profile.is_private = not profile.is_private
    profile.save(update_fields=["is_private"])

    messages.success(
        request,
        "Your account is now private."
        if profile.is_private
        else "Your account is now public.",
    )

    return redirect("accounts:settings")


class CustomPasswordResetView(PasswordResetView):
    template_name = "accounts/password_reset.html"
    email_template_name = "accounts/password_reset_email.html"
    subject_template_name = "accounts/password_reset_subject.txt"
    success_url = reverse_lazy("accounts:password_reset_done")


class CustomPasswordResetDoneView(PasswordResetDoneView):
    template_name = "accounts/password_reset_done.html"


class CustomPasswordResetConfirmView(PasswordResetConfirmView):
    template_name = "accounts/password_reset_confirm.html"
    success_url = reverse_lazy("accounts:password_reset_complete")


class CustomPasswordResetCompleteView(PasswordResetCompleteView):
    template_name = "accounts/password_reset_complete.html"
