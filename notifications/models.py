from django.conf import settings
from django.db import models

User = settings.AUTH_USER_MODEL


class Notification(models.Model):
    TYPES = [
        ("friend_request", "Friend request"),
        ("friend_accept", "Friend request accepted"),
        ("like", "Like"),
        ("comment", "Comment"),
        ("reply", "Reply"),
        ("mention", "Mention"),
        ("follow", "New follower"),
        ("message", "Message"),
        ("story_reaction", "Story reaction"),
        ("share", "Share"),
        ("group", "Group"),
        ("page", "Page"),
        ("system", "System"),
    ]

    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name="notifications")
    actor = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.CASCADE, related_name="actions"
    )
    kind = models.CharField(max_length=20, choices=TYPES)
    post = models.ForeignKey(
        "feed.Post", null=True, blank=True, on_delete=models.CASCADE, related_name="notifications"
    )
    comment = models.ForeignKey(
        "feed.Comment", null=True, blank=True, on_delete=models.CASCADE, related_name="notifications"
    )
    story = models.ForeignKey(
        "stories.Story", null=True, blank=True, on_delete=models.CASCADE, related_name="notifications"
    )
    conversation = models.ForeignKey(
        "messaging.Conversation",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    text = models.CharField(max_length=255, blank=True)
    url = models.CharField(max_length=500, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["recipient", "is_read", "-created_at"])]

    def __str__(self):
        return f"{self.kind} -> {self.recipient.username}"

    @property
    def target_url(self):
        if self.url:
            return self.url
        if self.post_id:
            return f"/feed/p/{self.post_id}/"
        if self.conversation_id:
            return f"/messages/{self.conversation_id}/"
        if self.actor_id:
            return f"/u/{self.actor.username}/"
        return "/notifications/"


class NotificationPreference(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="notification_prefs")
    likes = models.BooleanField(default=True)
    comments = models.BooleanField(default=True)
    follows = models.BooleanField(default=True)
    messages = models.BooleanField(default=True)
    stories = models.BooleanField(default=True)
    email_digest = models.BooleanField(default=False)

    def __str__(self):
        return f"Prefs<{self.user.username}>"
