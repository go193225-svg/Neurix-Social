from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer

from .models import Notification, NotificationPreference

PREF_MAP = {
    "like": "likes",
    "comment": "comments",
    "reply": "comments",
    "mention": "comments",
    "follow": "follows",
    "message": "messages",
    "story_reaction": "stories",
}


def notify(recipient, actor, kind, post=None, comment=None, story=None, conversation=None, text="", url=""):
    """Create a notification and push it over the recipient's websocket."""
    if recipient is None or (actor is not None and recipient.pk == actor.pk):
        return None

    pref_field = PREF_MAP.get(kind)
    if pref_field:
        prefs, _ = NotificationPreference.objects.get_or_create(user=recipient)
        if not getattr(prefs, pref_field, True):
            return None

    n = Notification.objects.create(
        recipient=recipient,
        actor=actor,
        kind=kind,
        post=post,
        comment=comment,
        story=story,
        conversation=conversation,
        text=text,
        url=url,
    )

    channel_layer = get_channel_layer()
    if channel_layer is not None:
        payload = {
            "id": n.pk,
            "kind": n.kind,
            "text": n.text or _default_text(n),
            "actor": actor.display if actor else "NEURIX",
            "actor_avatar": actor.profile.avatar_url if actor and hasattr(actor, "profile") else "",
            "url": n.target_url,
            "created_at": n.created_at.isoformat(),
        }
        try:
            async_to_sync(channel_layer.group_send)(
                f"notifications_{recipient.pk}",
                {"type": "notify.message", "payload": payload},
            )
        except Exception:
            pass
    return n


def _default_text(n):
    actor = n.actor.display if n.actor else "Someone"
    return {
        "friend_request": f"{actor} sent you a friend request",
        "friend_accept": f"{actor} accepted your friend request",
        "like": f"{actor} reacted to your post",
        "comment": f"{actor} commented on your post",
        "reply": f"{actor} replied to your comment",
        "mention": f"{actor} mentioned you",
        "follow": f"{actor} started following you",
        "message": f"{actor} sent you a message",
        "story_reaction": f"{actor} reacted to your story",
        "share": f"{actor} shared your post",
        "system": n.text or "System notification",
    }.get(n.kind, f"{actor} interacted with you")
