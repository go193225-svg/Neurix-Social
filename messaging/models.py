import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone

User = settings.AUTH_USER_MODEL


def attachment_upload_to(instance, filename):
    ext = filename.rsplit(".", 1)[-1].lower()
    return f"messages/{timezone.now():%Y/%m}/{uuid.uuid4().hex}.{ext}"


class Conversation(models.Model):
    KINDS = [("direct", "Direct"), ("group", "Group")]
    kind = models.CharField(max_length=10, choices=KINDS, default="direct")
    title = models.CharField(max_length=120, blank=True)
    participants = models.ManyToManyField(User, related_name="conversations")
    created_by = models.ForeignKey(
        User, null=True, on_delete=models.SET_NULL, related_name="created_conversations"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True, db_index=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self):
        return self.title or f"Conversation<{self.pk}>"

    @property
    def display_title(self):
        if self.title:
            return self.title
        others = [p for p in self.participants.all() if p.pk != self.created_by_id]
        return ", ".join(p.display for p in others[:3]) or "Conversation"

    def other_user(self, user):
        return self.participants.exclude(pk=user.pk).first()

    @classmethod
    def direct_between(cls, a, b):
        return (
            cls.objects.filter(kind="direct", participants=a)
            .filter(participants=b)
            .first()
        )

    def last_message(self):
        return self.messages.filter(is_deleted=False).order_by("-created_at").first()

    def unread_for(self, user):
        return self.messages.filter(is_deleted=False).exclude(sender=user).exclude(
            read_by=user
        ).count()


class Message(models.Model):
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name="messages")
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name="sent_messages")
    body = models.TextField(max_length=4000, blank=True)
    attachment = models.FileField(upload_to=attachment_upload_to, blank=True, null=True)
    attachment_type = models.CharField(max_length=10, blank=True)
    reply_to = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.SET_NULL, related_name="replies"
    )
    read_by = models.ManyToManyField(User, blank=True, related_name="read_messages")
    is_edited = models.BooleanField(default=False)
    is_deleted = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["created_at"]
        indexes = [models.Index(fields=["conversation", "-created_at"])]

    def __str__(self):
        return f"Message<{self.pk}>"

    def mark_read(self, user):
        self.read_by.add(user)
