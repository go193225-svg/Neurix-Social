import uuid

from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify

User = settings.AUTH_USER_MODEL


def group_cover_upload_to(instance, filename):
    ext = filename.rsplit(".", 1)[-1].lower()
    return f"groups/{uuid.uuid4().hex}.{ext}"


def page_cover_upload_to(instance, filename):
    ext = filename.rsplit(".", 1)[-1].lower()
    return f"pages/{uuid.uuid4().hex}.{ext}"


class Group(models.Model):
    PRIVACY = [("public", "Public"), ("private", "Private")]

    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    description = models.TextField(max_length=1000, blank=True)
    rules = models.TextField(max_length=2000, blank=True)
    cover = models.ImageField(upload_to=group_cover_upload_to, blank=True, null=True)
    privacy = models.CharField(max_length=10, choices=PRIVACY, default="public")
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name="owned_groups")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name)[:120] or "group"
            slug = base
            i = 1
            while Group.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                i += 1
                slug = f"{base}-{i}"
            self.slug = slug
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("communities:group_detail", args=[self.slug])

    @property
    def member_count(self):
        return self.memberships.count()

    def is_member(self, user):
        return bool(
            user and user.is_authenticated and self.memberships.filter(user=user).exists()
        )

    def is_admin(self, user):
        return bool(
            user
            and user.is_authenticated
            and (
                self.owner_id == user.pk
                or self.memberships.filter(user=user, role__in=["owner", "admin"]).exists()
            )
        )


class GroupMembership(models.Model):
    ROLES = [("member", "Member"), ("moderator", "Moderator"), ("admin", "Admin"), ("owner", "Owner")]

    group = models.ForeignKey(Group, on_delete=models.CASCADE, related_name="memberships")
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="group_memberships")
    role = models.CharField(max_length=12, choices=ROLES, default="member")
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("group", "user")
        ordering = ["joined_at"]

    def __str__(self):
        return f"{self.user} in {self.group} ({self.role})"


class GroupPost(models.Model):
    group = models.ForeignKey(Group, on_delete=models.CASCADE, related_name="posts")
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name="group_posts")
    content = models.TextField(max_length=5000)
    is_deleted = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"GroupPost<{self.pk}>"


class Page(models.Model):
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    description = models.TextField(max_length=1000, blank=True)
    category = models.CharField(max_length=60, blank=True)
    cover = models.ImageField(upload_to=page_cover_upload_to, blank=True, null=True)
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name="owned_pages")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name)[:120] or "page"
            slug = base
            i = 1
            while Page.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                i += 1
                slug = f"{base}-{i}"
            self.slug = slug
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("communities:page_detail", args=[self.slug])

    @property
    def follower_count(self):
        return self.followers.count()

    def is_admin(self, user):
        return bool(
            user
            and user.is_authenticated
            and (
                self.owner_id == user.pk
                or self.admins.filter(user=user).exists()
            )
        )


class PageFollower(models.Model):
    page = models.ForeignKey(Page, on_delete=models.CASCADE, related_name="followers")
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="followed_pages")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("page", "user")


class PageAdmin(models.Model):
    page = models.ForeignKey(Page, on_delete=models.CASCADE, related_name="admins")
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="admin_pages")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("page", "user")


class PagePost(models.Model):
    page = models.ForeignKey(Page, on_delete=models.CASCADE, related_name="posts")
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name="page_posts")
    content = models.TextField(max_length=5000)
    is_deleted = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"PagePost<{self.pk}>"
