import uuid

from django.contrib.auth.models import AbstractUser
from django.db import models
from django.urls import reverse
from django.utils import timezone


def avatar_upload_to(instance, filename):
    ext = filename.rsplit(".", 1)[-1].lower()
    return f"avatars/{instance.user_id}/{uuid.uuid4().hex}.{ext}"


def cover_upload_to(instance, filename):
    ext = filename.rsplit(".", 1)[-1].lower()
    return f"covers/{instance.user_id}/{uuid.uuid4().hex}.{ext}"


class User(AbstractUser):
    """Custom user. `is_owner` is the platform-owner role and is never
    grantable through any public form or API."""

    email = models.EmailField(unique=True)
    email_verified = models.BooleanField(default=False)
    is_owner = models.BooleanField(
        default=False,
        help_text="Platform owner (MALIK HAFEEZ). Protected role.",
    )
    last_seen = models.DateTimeField(default=timezone.now)

    REQUIRED_FIELDS = ["email"]

    class Meta:
        ordering = ["-date_joined"]

    def __str__(self):
        return self.username

    @property
    def display(self):
        return self.profile.display_name or self.username

    @property
    def is_online(self):
        return (timezone.now() - self.last_seen).total_seconds() < 300

    def get_absolute_url(self):
        return reverse("accounts:profile", args=[self.username])

    def save(self, *args, **kwargs):
        # Guard: only a superuser may hold the owner role.
        if self.is_owner and not self.is_superuser:
            self.is_superuser = True
            self.is_staff = True
        super().save(*args, **kwargs)


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    display_name = models.CharField(max_length=80, blank=True)
    bio = models.TextField(max_length=500, blank=True)
    location = models.CharField(max_length=120, blank=True)
    website = models.URLField(max_length=250, blank=True)
    avatar = models.ImageField(upload_to=avatar_upload_to, blank=True, null=True)
    cover = models.ImageField(upload_to=cover_upload_to, blank=True, null=True)
    is_private = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Profile<{self.user.username}>"

    @property
    def avatar_url(self):
        if self.avatar:
            return self.avatar.url
        return "/static/img/avatar-default.svg"

    @property
    def cover_url(self):
        if self.cover:
            return self.cover.url
        return "/static/img/cover-default.svg"


class Follow(models.Model):
    follower = models.ForeignKey(User, on_delete=models.CASCADE, related_name="following_set")
    following = models.ForeignKey(User, on_delete=models.CASCADE, related_name="follower_set")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("follower", "following")
        indexes = [models.Index(fields=["following", "-created_at"])]

    def __str__(self):
        return f"{self.follower} -> {self.following}"


class Block(models.Model):
    blocker = models.ForeignKey(User, on_delete=models.CASCADE, related_name="blocking_set")
    blocked = models.ForeignKey(User, on_delete=models.CASCADE, related_name="blocked_by_set")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("blocker", "blocked")

    def __str__(self):
        return f"{self.blocker} x {self.blocked}"


class EmailVerificationToken(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="verify_tokens")
    token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    used = models.BooleanField(default=False)

    def is_valid(self):
        return not self.used and (timezone.now() - self.created_at).days < 3
