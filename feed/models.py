import re
import uuid

from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify

User = settings.AUTH_USER_MODEL


def post_media_upload_to(instance, filename):
    ext = filename.rsplit(".", 1)[-1].lower()
    return f"posts/{timezone.now():%Y/%m}/{uuid.uuid4().hex}.{ext}"


class Hashtag(models.Model):
    name = models.CharField(max_length=80, unique=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"#{self.name}"

    @classmethod
    def extract(cls, text):
        return {t.lower() for t in re.findall(r"#(\w{1,80})", text or "")}

    @classmethod
    def sync_for_post(cls, post):
        names = cls.extract(post.content)
        tags = [cls.objects.get_or_create(name=n)[0] for n in names]
        post.hashtags.set(tags)
        return tags


class Post(models.Model):
    PRIVACY_CHOICES = [
        ("public", "Public"),
        ("friends", "Friends"),
        ("private", "Only me"),
    ]
    KIND_CHOICES = [
        ("text", "Text"),
        ("photo", "Photo"),
        ("video", "Video"),
        ("reel", "Reel"),
        ("share", "Shared"),
    ]

    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name="posts")
    content = models.TextField(max_length=5000, blank=True)
    kind = models.CharField(max_length=10, choices=KIND_CHOICES, default="text")
    privacy = models.CharField(max_length=10, choices=PRIVACY_CHOICES, default="public")
    shared_from = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.SET_NULL, related_name="shares"
    )
    hashtags = models.ManyToManyField(Hashtag, blank=True, related_name="posts")
    is_edited = models.BooleanField(default=False)
    is_deleted = models.BooleanField(default=False)
    is_pinned = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["author", "-created_at"]),
            models.Index(fields=["privacy", "-created_at"]),
        ]

    def __str__(self):
        return f"Post<{self.pk}> by {self.author.username}"

    def get_absolute_url(self):
        return reverse("feed:post_detail", args=[self.pk])

    @property
    def like_count(self):
        return self.reactions.filter(kind="like").count()

    @property
    def comment_count(self):
        return self.comments.filter(is_deleted=False).count()

    @property
    def share_count(self):
        return self.shares.filter(is_deleted=False).count()

    def can_view(self, user):
        if self.is_deleted:
            return False
        if self.privacy == "public":
            return True
        if not user or not user.is_authenticated:
            return False
        if user.pk == self.author_id or user.is_owner:
            return True
        if self.privacy == "private":
            return False
        from social.models import Friendship

        return Friendship.are_friends(user, self.author)

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if self.content:
            Hashtag.sync_for_post(self)


class PostMedia(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="media")
    file = models.FileField(upload_to=post_media_upload_to)
    media_type = models.CharField(
        max_length=10,
        choices=[("image", "Image"), ("video", "Video")],
        default="image",
    )
    order = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return f"{self.media_type} for post {self.post_id}"


class Comment(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="comments")
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name="comments")
    parent = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.CASCADE, related_name="replies"
    )
    content = models.TextField(max_length=2000)
    is_deleted = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["created_at"]
        indexes = [models.Index(fields=["post", "created_at"])]

    def __str__(self):
        return f"Comment<{self.pk}>"


class Reaction(models.Model):
    KINDS = [
        ("like", "Like"),
        ("love", "Love"),
        ("haha", "Haha"),
        ("wow", "Wow"),
        ("sad", "Sad"),
        ("angry", "Angry"),
    ]
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="reactions")
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="reactions")
    kind = models.CharField(max_length=10, choices=KINDS, default="like")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("post", "user")

    def __str__(self):
        return f"{self.user} {self.kind} {self.post_id}"


class SavedPost(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="saves")
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="saved_posts")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("post", "user")
        ordering = ["-created_at"]


class Report(models.Model):
    REASONS = [
        ("spam", "Spam"),
        ("harassment", "Harassment or bullying"),
        ("hate", "Hate speech"),
        ("violence", "Violence"),
        ("nudity", "Nudity"),
        ("misinformation", "Misinformation"),
        ("other", "Other"),
    ]
    STATUS = [("open", "Open"), ("reviewing", "Reviewing"), ("resolved", "Resolved"), ("dismissed", "Dismissed")]

    reporter = models.ForeignKey(User, on_delete=models.CASCADE, related_name="reports_made")
    post = models.ForeignKey(Post, null=True, blank=True, on_delete=models.CASCADE, related_name="reports")
    comment = models.ForeignKey(Comment, null=True, blank=True, on_delete=models.CASCADE, related_name="reports")
    reported_user = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.CASCADE, related_name="reports_against"
    )
    reason = models.CharField(max_length=20, choices=REASONS)
    details = models.TextField(blank=True, max_length=1000)
    status = models.CharField(max_length=12, choices=STATUS, default="open")
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Report<{self.pk}> {self.reason}"
