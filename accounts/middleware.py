from django.contrib.auth import get_user_model
from django.utils import timezone


class LastSeenMiddleware:
    """Throttled last-seen update used for online status."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, "user", None)
        if user is not None and user.is_authenticated:
            now = timezone.now()
            last_seen = getattr(user, "last_seen", None)
            if last_seen is None or (now - last_seen).total_seconds() > 60:
                get_user_model().objects.filter(pk=user.pk).update(last_seen=now)
                user.last_seen = now
        return self.get_response(request)
