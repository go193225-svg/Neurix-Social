from .models import Notification


def notifications(request):
    if not getattr(request, "user", None) or not request.user.is_authenticated:
        return {"unread_notifications": 0, "recent_notifications": []}
    qs = Notification.objects.filter(recipient=request.user)
    return {
        "unread_notifications": qs.filter(is_read=False).count(),
        "recent_notifications": qs.select_related("actor__profile")[:8],
    }
