from django.contrib import messages as flash
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.models import Block, User
from notifications.utils import notify

from .models import Conversation, Message


@login_required
def inbox(request):
    convos = (
        Conversation.objects.filter(participants=request.user)
        .prefetch_related("participants__profile")
        .order_by("-updated_at")
    )
    data = []
    for c in convos:
        last = c.last_message()
        data.append({"conversation": c, "last": last, "unread": c.unread_for(request.user)})
    return render(request, "messaging/inbox.html", {"conversations": data})


@login_required
def start_direct(request, username):
    target = get_object_or_404(User, username=username)
    if target == request.user:
        flash.error(request, "You can't message yourself.")
        return redirect("messaging:inbox")
    if Block.objects.filter(
        Q(blocker=request.user, blocked=target) | Q(blocker=target, blocked=request.user)
    ).exists():
        flash.error(request, "You can't message this user.")
        return redirect("accounts:profile", username=username)

    convo = Conversation.direct_between(request.user, target)
    if not convo:
        convo = Conversation.objects.create(kind="direct", created_by=request.user)
        convo.participants.add(request.user, target)
    return redirect("messaging:conversation", pk=convo.pk)


@login_required
def conversation(request, pk):
    convo = get_object_or_404(
        Conversation.objects.prefetch_related("participants__profile"), pk=pk
    )
    if not convo.participants.filter(pk=request.user.pk).exists():
        flash.error(request, "You don't have access to this conversation.")
        return redirect("messaging:inbox")

    msgs = convo.messages.filter(is_deleted=False).select_related(
        "sender__profile", "reply_to__sender__profile"
    ).prefetch_related("read_by")
    for m in msgs.exclude(sender=request.user):
        m.mark_read(request.user)

    return render(
        request,
        "messaging/conversation.html",
        {"conversation": convo, "messages": msgs, "other": convo.other_user(request.user)},
    )


@login_required
@require_POST
def send_message(request, pk):
    convo = get_object_or_404(Conversation, pk=pk)
    if not convo.participants.filter(pk=request.user.pk).exists():
        return JsonResponse({"error": "forbidden"}, status=403)

    body = (request.POST.get("body") or "").strip()
    attachment = request.FILES.get("attachment")
    if not body and not attachment:
        return JsonResponse({"error": "Message cannot be empty."}, status=400)
    if attachment and attachment.size > 25 * 1024 * 1024:
        return JsonResponse({"error": "Attachment exceeds 25 MB."}, status=400)

    reply_to = None
    if request.POST.get("reply_to"):
        reply_to = Message.objects.filter(pk=request.POST["reply_to"], conversation=convo).first()

    msg = Message.objects.create(
        conversation=convo,
        sender=request.user,
        body=body,
        attachment=attachment,
        attachment_type=(attachment.content_type if attachment else ""),
        reply_to=reply_to,
    )
    convo.save(update_fields=["updated_at"])

    for p in convo.participants.exclude(pk=request.user.pk):
        notify(p, request.user, "message", conversation=convo, text=f"{request.user.display}: {body[:60]}")

    return JsonResponse(
        {
            "id": msg.pk,
            "body": msg.body,
            "sender": request.user.display,
            "sender_id": request.user.pk,
            "created_at": msg.created_at.isoformat(),
            "attachment": msg.attachment.url if msg.attachment else None,
        }
    )


@login_required
@require_POST
def edit_message(request, pk):
    msg = get_object_or_404(Message, pk=pk, sender=request.user)
    body = (request.POST.get("body") or "").strip()
    if not body:
        return JsonResponse({"error": "Message cannot be empty."}, status=400)
    msg.body = body
    msg.is_edited = True
    msg.save(update_fields=["body", "is_edited", "updated_at"])
    return JsonResponse({"ok": True, "body": msg.body})


@login_required
@require_POST
def delete_message(request, pk):
    msg = get_object_or_404(Message, pk=pk, sender=request.user)
    msg.is_deleted = True
    msg.save(update_fields=["is_deleted"])
    return JsonResponse({"ok": True})


@login_required
@require_POST
def create_group(request):
    title = (request.POST.get("title") or "").strip()
    ids = request.POST.getlist("participants")
    if not title:
        flash.error(request, "Group name is required.")
        return redirect("messaging:inbox")
    convo = Conversation.objects.create(kind="group", title=title, created_by=request.user)
    convo.participants.add(request.user)
    for uid in ids:
        u = User.objects.filter(pk=uid).first()
        if u:
            convo.participants.add(u)
    flash.success(request, "Group conversation created.")
    return redirect("messaging:conversation", pk=convo.pk)


@login_required
def search_conversations(request):
    q = (request.GET.get("q") or "").strip()
    results = []
    if q:
        results = Message.objects.filter(
            conversation__participants=request.user, body__icontains=q, is_deleted=False
        ).select_related("conversation", "sender__profile")[:30]
    return render(request, "messaging/search.html", {"q": q, "results": results})
