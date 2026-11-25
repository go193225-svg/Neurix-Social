from .models import Message


def unread_messages(request):
    if not getattr(request, "user", None) or not request.user.is_authenticated:
        return {"unread_messages": 0}
    count = (
        Message.objects.filter(conversation__participants=request.user, is_deleted=False)
        .exclude(sender=request.user)
        .exclude(read_by=request.user)
        .count()
    )
    return {"unread_messages": count}
