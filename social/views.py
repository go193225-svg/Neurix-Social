from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.models import Block, Follow, User
from notifications.utils import notify

from .models import FriendRequest, Friendship


@login_required
def friends_page(request):
    friends = Friendship.friends_of(request.user).select_related("profile")
    incoming = FriendRequest.objects.filter(
        receiver=request.user, status="pending"
    ).select_related("sender__profile")
    outgoing = FriendRequest.objects.filter(
        sender=request.user, status="pending"
    ).select_related("receiver__profile")
    return render(
        request,
        "social/friends.html",
        {"friends": friends, "incoming": incoming, "outgoing": outgoing},
    )


@login_required
@require_POST
def send_request(request, username):
    target = get_object_or_404(User, username=username)
    if target == request.user:
        messages.error(request, "You can't add yourself.")
        return redirect("accounts:profile", username=username)
    if Friendship.are_friends(request.user, target):
        messages.info(request, "You're already friends.")
        return redirect("accounts:profile", username=username)
    if Block.objects.filter(Q(blocker=request.user, blocked=target) | Q(blocker=target, blocked=request.user)).exists():
        messages.error(request, "Unable to send request.")
        return redirect("accounts:profile", username=username)

    existing = FriendRequest.objects.filter(
        Q(sender=request.user, receiver=target) | Q(sender=target, receiver=request.user)
    ).first()
    if existing:
        if existing.status == "pending" and existing.receiver == request.user:
            # They already asked us — accept it.
            existing.status = "accepted"
            existing.save(update_fields=["status"])
            Friendship.make(request.user, target)
            notify(target, request.user, "friend_accept")
            messages.success(request, f"You are now friends with {target.display}.")
        elif existing.status in ("rejected", "cancelled"):
            existing.sender = request.user
            existing.receiver = target
            existing.status = "pending"
            existing.save()
            notify(target, request.user, "friend_request")
            messages.success(request, "Friend request sent.")
        else:
            messages.info(request, "A request is already pending.")
        return redirect("accounts:profile", username=username)

    FriendRequest.objects.create(sender=request.user, receiver=target)
    notify(target, request.user, "friend_request")
    messages.success(request, f"Friend request sent to {target.display}.")
    return redirect("accounts:profile", username=username)


@login_required
@require_POST
def respond_request(request, pk, action):
    fr = get_object_or_404(FriendRequest, pk=pk, receiver=request.user, status="pending")
    if action == "accept":
        fr.status = "accepted"
        fr.save(update_fields=["status"])
        Friendship.make(fr.sender, fr.receiver)
        notify(fr.sender, request.user, "friend_accept")
        messages.success(request, f"You are now friends with {fr.sender.display}.")
    elif action == "reject":
        fr.status = "rejected"
        fr.save(update_fields=["status"])
        messages.info(request, "Friend request rejected.")
    else:
        messages.error(request, "Unknown action.")
    return redirect("social:friends")


@login_required
@require_POST
def cancel_request(request, pk):
    fr = get_object_or_404(FriendRequest, pk=pk, sender=request.user, status="pending")
    fr.status = "cancelled"
    fr.save(update_fields=["status"])
    messages.info(request, "Friend request cancelled.")
    return redirect("social:friends")


@login_required
@require_POST
def remove_friend(request, username):
    target = get_object_or_404(User, username=username)
    Friendship.remove(request.user, target)
    messages.success(request, f"Removed {target.display} from your friends.")
    return redirect("accounts:profile", username=username)


@login_required
@require_POST
def follow(request, username):
    target = get_object_or_404(User, username=username)
    if target == request.user:
        return JsonResponse({"error": "cannot follow yourself"}, status=400)
    obj, created = Follow.objects.get_or_create(follower=request.user, following=target)
    if not created:
        obj.delete()
    else:
        notify(target, request.user, "follow")
    return JsonResponse(
        {
            "following": created,
            "followers": Follow.objects.filter(following=target).count(),
        }
    )


def followers_list(request, username):
    user = get_object_or_404(User, username=username)
    people = User.objects.filter(following_set__following=user).select_related("profile")
    return render(
        request,
        "social/people_list.html",
        {"title": f"{user.display}'s followers", "people": people, "owner": user},
    )


def following_list(request, username):
    user = get_object_or_404(User, username=username)
    people = User.objects.filter(follower_set__follower=user).select_related("profile")
    return render(
        request,
        "social/people_list.html",
        {"title": f"{user.display} follows", "people": people, "owner": user},
    )


@login_required
def suggestions(request):
    from feed.views import _suggested_users

    people = _suggested_users(request.user, limit=24)
    return render(
        request,
        "social/people_list.html",
        {"title": "People you may know", "people": people, "owner": None},
    )


@login_required
@require_POST
def block_user(request, username):
    target = get_object_or_404(User, username=username)
    if target == request.user:
        messages.error(request, "You can't block yourself.")
        return redirect("accounts:profile", username=username)
    Block.objects.get_or_create(blocker=request.user, blocked=target)
    Friendship.remove(request.user, target)
    Follow.objects.filter(
        Q(follower=request.user, following=target) | Q(follower=target, following=request.user)
    ).delete()
    messages.success(request, f"You blocked {target.display}.")
    return redirect("accounts:profile", username=username)


@login_required
@require_POST
def unblock_user(request, username):
    target = get_object_or_404(User, username=username)
    Block.objects.filter(blocker=request.user, blocked=target).delete()
    messages.success(request, f"You unblocked {target.display}.")
    return redirect("accounts:profile", username=username)


@login_required
def blocked_list(request):
    blocks = Block.objects.filter(blocker=request.user).select_related("blocked__profile")
    return render(request, "social/blocked.html", {"blocks": blocks})


def search(request):
    q = (request.GET.get("q") or "").strip()
    people = User.objects.none()
    posts = []
    tags = []
    groups = []
    pages = []
    if q:
        people = User.objects.filter(
            Q(username__icontains=q)
            | Q(first_name__icontains=q)
            | Q(last_name__icontains=q)
            | Q(profile__display_name__icontains=q)
        ).select_related("profile")[:20]

        from feed.models import Hashtag, Post
        from feed.views import _visible_posts

        posts = _visible_posts(request.user).filter(
            Q(content__icontains=q) | Q(hashtags__name__icontains=q)
        ).distinct()[:20]
        tags = Hashtag.objects.filter(name__icontains=q)[:15]

        from communities.models import Group, Page

        groups = Group.objects.filter(Q(name__icontains=q) | Q(description__icontains=q))[:10]
        pages = Page.objects.filter(Q(name__icontains=q) | Q(description__icontains=q))[:10]

    return render(
        request,
        "social/search.html",
        {"q": q, "people": people, "posts": posts, "tags": tags, "groups": groups, "pages": pages},
    )
