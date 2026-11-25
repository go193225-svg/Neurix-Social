from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.models import Block
from notifications.utils import notify
from social.models import Friendship

from .models import Story, StoryReaction, StoryView


def _visible_stories(user):
    qs = Story.active().select_related("author__profile").prefetch_related("views", "reactions")
    if not user or not user.is_authenticated:
        return qs.filter(privacy="public")
    friend_ids = list(Friendship.friends_of(user).values_list("pk", flat=True))
    blocked = Block.objects.filter(Q(blocker=user) | Q(blocked=user)).values_list(
        "blocker_id", "blocked_id"
    )
    blocked_ids = {b for pair in blocked for b in pair}
    return qs.exclude(author_id__in=blocked_ids).filter(
        Q(privacy="public") | Q(author=user) | Q(privacy="friends", author_id__in=friend_ids)
    )


def story_bar(request):
    stories = _visible_stories(request.user)
    grouped = {}
    for s in stories:
        grouped.setdefault(s.author_id, {"author": s.author, "stories": []})["stories"].append(s)
    return render(request, "stories/_bar.html", {"groups": grouped.values()})


@login_required
def create_story(request):
    if request.method == "POST":
        f = request.FILES.get("file")
        if not f:
            messages.error(request, "Choose an image or video for your story.")
            return redirect("feed:home")
        ctype = getattr(f, "content_type", "")
        if not (ctype.startswith("image/") or ctype.startswith("video/")):
            messages.error(request, "Stories must be an image or video.")
            return redirect("feed:home")
        if f.size > 25 * 1024 * 1024:
            messages.error(request, "Story file must be under 25 MB.")
            return redirect("feed:home")
        Story.objects.create(
            author=request.user,
            file=f,
            media_type="video" if ctype.startswith("video/") else "image",
            caption=(request.POST.get("caption") or "")[:300],
            privacy=request.POST.get("privacy", "public"),
        )
        messages.success(request, "Story published — it disappears in 24 hours.")
        return redirect("feed:home")
    return render(request, "stories/create.html")


def view_story(request, pk):
    story = get_object_or_404(Story.objects.select_related("author__profile"), pk=pk)
    if not story.can_view(request.user):
        messages.error(request, "This story is unavailable.")
        return redirect("feed:home")
    if request.user.is_authenticated and request.user.pk != story.author_id:
        StoryView.objects.get_or_create(story=story, viewer=request.user)
    return render(request, "stories/view.html", {"story": story})


@login_required
@require_POST
def react_story(request, pk):
    story = get_object_or_404(Story, pk=pk)
    if not story.can_view(request.user):
        return JsonResponse({"error": "forbidden"}, status=403)
    emoji = request.POST.get("emoji", "❤️")[:8]
    obj, created = StoryReaction.objects.get_or_create(
        story=story, user=request.user, defaults={"emoji": emoji}
    )
    if not created:
        obj.emoji = emoji
        obj.save(update_fields=["emoji"])
    if story.author != request.user:
        notify(story.author, request.user, "story_reaction", story=story)
    return JsonResponse({"ok": True, "count": story.reactions.count()})


@login_required
def story_viewers(request, pk):
    story = get_object_or_404(Story, pk=pk, author=request.user)
    viewers = story.views.select_related("viewer__profile")
    return render(request, "stories/viewers.html", {"story": story, "viewers": viewers})


@login_required
@require_POST
def delete_story(request, pk):
    story = get_object_or_404(Story, pk=pk, author=request.user)
    story.delete()
    messages.success(request, "Story deleted.")
    return redirect("feed:home")
