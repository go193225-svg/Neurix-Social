import uuid
from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone

User = settings.AUTH_USER_MODEL


def story_upload_to(instance, filename):
    ext = filename.rsplit(".", 1)[-1].lower()
    return f"stories/{timezone.now():%Y/%m/%d}/{uuid.uuid4().hex}.{ext}"


class Story(models.Model):
    PRIVACY = [("public", "Public"), ("friends", "Friends"), ("private", "Only me")]

    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name="stories")
    file = models.FileField(upload_to=story_upload_to)
    media_type = models.CharField(
        max_length=10, choices=[("image", "Image"), ("video", "Video")], default="image"
    )
    caption = models.CharField(max_length=300, blank=True)
    privacy = models.CharField(max_length=10, choices=PRIVACY, default="public")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    expires_at = models.DateTimeField(db_index=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Story<{self.pk}> by {self.author.username}"

    def save(self, *args, **kwargs):
        if not self.expires_at:
            self.expires_at = timezone.now() + timedelta(hours=24)
        super().save(*args, **kwargs)

    @property
    def is_active(self):
        return self.expires_at > timezone.now()

    @classmethod
    def active(cls):
        return cls.objects.filter(expires_at__gt=timezone.now())

    def can_view(self, user):
        if not self.is_active:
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


class StoryView(models.Model):
    story = models.ForeignKey(Story, on_delete=models.CASCADE, related_name="views")
    viewer = models.ForeignKey(User, on_delete=models.CASCADE, related_name="story_views")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("story", "viewer")


class StoryReaction(models.Model):
    story = models.ForeignKey(Story, on_delete=models.CASCADE, related_name="reactions")
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="story_reactions")
    emoji = models.CharField(max_length=8, default="❤️")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("story", "user")
