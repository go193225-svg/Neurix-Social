from django.conf import settings
from django.db import models
from django.db.models import Q

User = settings.AUTH_USER_MODEL


class FriendRequest(models.Model):
    STATUS = [
        ("pending", "Pending"),
        ("accepted", "Accepted"),
        ("rejected", "Rejected"),
        ("cancelled", "Cancelled"),
    ]
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name="sent_friend_requests")
    receiver = models.ForeignKey(User, on_delete=models.CASCADE, related_name="received_friend_requests")
    status = models.CharField(max_length=10, choices=STATUS, default="pending")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["sender", "receiver"], name="unique_friend_request_pair"
            )
        ]
        indexes = [models.Index(fields=["receiver", "status"])]

    def __str__(self):
        return f"{self.sender} -> {self.receiver} ({self.status})"


class Friendship(models.Model):
    """Undirected friendship stored once with user_low < user_high."""

    user_low = models.ForeignKey(User, on_delete=models.CASCADE, related_name="friendships_low")
    user_high = models.ForeignKey(User, on_delete=models.CASCADE, related_name="friendships_high")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user_low", "user_high")
        indexes = [models.Index(fields=["user_low"]), models.Index(fields=["user_high"])]

    def __str__(self):
        return f"{self.user_low} <-> {self.user_high}"

    @classmethod
    def make(cls, a, b):
        if a.pk == b.pk:
            return None
        low, high = (a, b) if a.pk < b.pk else (b, a)
        obj, _ = cls.objects.get_or_create(user_low=low, user_high=high)
        return obj

    @classmethod
    def are_friends(cls, a, b):
        if not a or not b or not a.is_authenticated:
            return False
        low, high = (a, b) if a.pk < b.pk else (b, a)
        return cls.objects.filter(user_low=low, user_high=high).exists()

    @classmethod
    def friends_of(cls, user):
        from django.contrib.auth import get_user_model

        ids = cls.objects.filter(Q(user_low=user) | Q(user_high=user)).values_list(
            "user_low_id", "user_high_id"
        )
        out = set()
        for low, high in ids:
            out.add(low)
            out.add(high)
        out.discard(user.pk)
        return get_user_model().objects.filter(pk__in=out)

    @classmethod
    def remove(cls, a, b):
        low, high = (a, b) if a.pk < b.pk else (b, a)
        cls.objects.filter(user_low=low, user_high=high).delete()
