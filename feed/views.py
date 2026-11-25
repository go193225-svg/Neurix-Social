from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.models import Block, Follow
from notifications.utils import notify
from social.models import Friendship

from .forms import CommentForm, PostForm, ReportForm
from .models import Comment, Post, PostMedia, Reaction, Report, SavedPost


def _visible_posts(user):
    """Posts the given user is allowed to see."""
    qs = Post.objects.filter(is_deleted=False).select_related(
        "author__profile", "shared_from__author__profile"
    ).prefetch_related("media", "reactions", "comments", "hashtags")

    if not user or not user.is_authenticated:
        return qs.filter(privacy="public")

    blocked_ids = set()
    for a, b in Block.objects.filter(Q(blocker=user) | Q(blocked=user)).values_list(
        "blocker_id", "blocked_id"
    ):
        blocked_ids.add(a)
        blocked_ids.add(b)
    blocked_ids.discard(user.pk)

    friend_ids = list(Friendship.friends_of(user).values_list("pk", flat=True))
    following_ids = list(Follow.objects.filter(follower=user).values_list("following_id", flat=True))

    qs = qs.exclude(author_id__in=blocked_ids)
    return qs.filter(
        Q(privacy="public")
        | Q(author=user)
        | Q(privacy="friends", author_id__in=friend_ids + following_ids)
    )


def home(request):
    if not request.user.is_authenticated:
        return redirect("accounts:landing")

    sort = request.GET.get("sort", "recent")
    qs = _visible_posts(request.user)

    if sort == "popular":
        qs = qs.annotate(
            score=Count("reactions", distinct=True) + Count("comments", distinct=True)
        ).order_by("-score", "-created_at")
    else:
        qs = qs.order_by("-created_at")

    paginator = Paginator(qs, 10)
    page = paginator.get_page(request.GET.get("page"))

    if request.headers.get("x-requested-with") == "XMLHttpRequest":
        return render(request, "feed/_post_list.html", {"posts": page, "page_obj": page})

    context = {
        "posts": page,
        "page_obj": page,
        "sort": sort,
        "post_form": PostForm(),
        "suggested": _suggested_users(request.user)[:5],
        "story_groups": _story_groups(request.user),
        "trending_tags": _trending_tags(),
        "liked_ids": set(
            Reaction.objects.filter(user=request.user).values_list("post_id", flat=True)
        ),
        "saved_ids": set(
            SavedPost.objects.filter(user=request.user).values_list("post_id", flat=True)
        ),
    }
    return render(request, "feed/home.html", context)


def _user_post_flags(user):
    if not user or not user.is_authenticated:
        return {"liked_ids": set(), "saved_ids": set()}
    return {
        "liked_ids": set(Reaction.objects.filter(user=user).values_list("post_id", flat=True)),
        "saved_ids": set(SavedPost.objects.filter(user=user).values_list("post_id", flat=True)),
    }


def _story_groups(user):
    from stories.views import _visible_stories

    grouped = {}
    for s in _visible_stories(user):
        grouped.setdefault(s.author_id, {"author": s.author, "stories": []})["stories"].append(s)
    return list(grouped.values())


def _trending_tags(limit=8):
    from .models import Hashtag

    return (
        Hashtag.objects.annotate(n=Count("posts", filter=Q(posts__is_deleted=False)))
        .filter(n__gt=0)
        .order_by("-n")[:limit]
    )


def _suggested_users(user, limit=8):
    from accounts.models import User

    friend_ids = set(Friendship.friends_of(user).values_list("pk", flat=True))
    following_ids = set(Follow.objects.filter(follower=user).values_list("following_id", flat=True))
    blocked_ids = set()
    for a, b in Block.objects.filter(Q(blocker=user) | Q(blocked=user)).values_list(
        "blocker_id", "blocked_id"
    ):
        blocked_ids.add(a)
        blocked_ids.add(b)
    exclude = friend_ids | following_ids | blocked_ids | {user.pk}
    return (
        User.objects.exclude(pk__in=exclude)
        .select_related("profile")
        .order_by("-date_joined")[:limit]
    )


def explore(request):
    qs = _visible_posts(request.user).filter(privacy="public")
    qs = qs.annotate(
        score=Count("reactions", distinct=True) * 2 + Count("comments", distinct=True)
    ).order_by("-score", "-created_at")
    paginator = Paginator(qs, 12)
    page = paginator.get_page(request.GET.get("page"))
    ctx = {"posts": page, "page_obj": page}
    if request.user.is_authenticated:
        ctx["liked_ids"] = set(
            Reaction.objects.filter(user=request.user).values_list("post_id", flat=True)
        )
        ctx["saved_ids"] = set(
            SavedPost.objects.filter(user=request.user).values_list("post_id", flat=True)
        )
    return render(request, "feed/explore.html", ctx)


@login_required
def create_post(request):
    if request.method != "POST":
        return redirect("feed:home")
    form = PostForm(request.POST, request.FILES)
    files = request.FILES.getlist("media")
    if not form.is_valid():
        for field, errs in form.errors.items():
            for e in errs:
                messages.error(request, f"{field}: {e}")
        return redirect("feed:home")

    post = form.save(commit=False)
    post.author = request.user
    if not post.content and not files:
        messages.error(request, "Write something or attach media.")
        return redirect("feed:home")

    kinds = []
    for f in files:
        ctype = getattr(f, "content_type", "")
        if ctype.startswith("video/"):
            kinds.append("video")
        elif ctype.startswith("image/"):
            kinds.append("image")
        else:
            messages.error(request, f"Unsupported file type: {f.name}")
            return redirect("feed:home")
        if f.size > 25 * 1024 * 1024:
            messages.error(request, f"{f.name} exceeds the 25 MB limit.")
            return redirect("feed:home")

    if "video" in kinds:
        post.kind = "video"
    elif kinds:
        post.kind = "photo"
    post.save()

    for i, f in enumerate(files):
        PostMedia.objects.create(
            post=post,
            file=f,
            media_type="video" if getattr(f, "content_type", "").startswith("video/") else "image",
            order=i,
        )

    messages.success(request, "Post published.")
    return redirect("feed:post_detail", pk=post.pk)


def post_detail(request, pk):
    post = get_object_or_404(
        Post.objects.select_related("author__profile").prefetch_related("media", "hashtags"), pk=pk
    )
    if not post.can_view(request.user):
        messages.error(request, "You don't have permission to view this post.")
        return redirect("feed:home")
    comments = post.comments.filter(is_deleted=False, parent__isnull=True).select_related(
        "author__profile"
    ).prefetch_related("replies__author__profile")
    return render(
        request,
        "feed/post_detail.html",
        {
            "post": post,
            "comments": comments,
            "comment_form": CommentForm(),
            **_user_post_flags(request.user),
        },
    )


@login_required
@require_POST
def edit_post(request, pk):
    post = get_object_or_404(Post, pk=pk, author=request.user)
    content = (request.POST.get("content") or "").strip()
    privacy = request.POST.get("privacy", post.privacy)
    if not content and not post.media.exists():
        messages.error(request, "Post cannot be empty.")
        return redirect("feed:post_detail", pk=pk)
    post.content = content
    if privacy in dict(Post.PRIVACY_CHOICES):
        post.privacy = privacy
    post.is_edited = True
    post.save()
    messages.success(request, "Post updated.")
    return redirect("feed:post_detail", pk=pk)


@login_required
@require_POST
def delete_post(request, pk):
    post = get_object_or_404(Post, pk=pk)
    if post.author != request.user and not request.user.is_owner:
        messages.error(request, "You can only delete your own posts.")
        return redirect("feed:post_detail", pk=pk)
    post.is_deleted = True
    post.save(update_fields=["is_deleted"])
    messages.success(request, "Post deleted.")
    return redirect("feed:home")


@login_required
@require_POST
def react(request, pk):
    post = get_object_or_404(Post, pk=pk)
    if not post.can_view(request.user):
        return JsonResponse({"error": "forbidden"}, status=403)
    kind = request.POST.get("kind", "like")
    if kind not in dict(Reaction.KINDS):
        kind = "like"
    reaction, created = Reaction.objects.get_or_create(
        post=post, user=request.user, defaults={"kind": kind}
    )
    if not created:
        if reaction.kind == kind:
            reaction.delete()
            active = None
        else:
            reaction.kind = kind
            reaction.save(update_fields=["kind"])
            active = kind
    else:
        active = kind
        if post.author != request.user:
            notify(post.author, request.user, "like", post=post)

    return JsonResponse(
        {
            "active": active,
            "count": post.reactions.count(),
            "likes": post.reactions.filter(kind="like").count(),
        }
    )


@login_required
@require_POST
def add_comment(request, pk):
    post = get_object_or_404(Post, pk=pk)
    if not post.can_view(request.user):
        return JsonResponse({"error": "forbidden"}, status=403)
    form = CommentForm(request.POST)
    if not form.is_valid():
        return JsonResponse({"error": "Comment cannot be empty."}, status=400)
    parent = None
    parent_id = request.POST.get("parent")
    if parent_id:
        parent = Comment.objects.filter(pk=parent_id, post=post).first()
    comment = form.save(commit=False)
    comment.post = post
    comment.author = request.user
    comment.parent = parent
    comment.save()

    if post.author != request.user:
        notify(post.author, request.user, "comment", post=post, comment=comment)
    if parent and parent.author != request.user:
        notify(parent.author, request.user, "reply", post=post, comment=comment)

    return render(request, "feed/_comment.html", {"comment": comment, "post": post})


@login_required
@require_POST
def delete_comment(request, pk):
    comment = get_object_or_404(Comment, pk=pk)
    if (
        comment.author != request.user
        and comment.post.author != request.user
        and not request.user.is_owner
    ):
        return JsonResponse({"error": "forbidden"}, status=403)
    comment.is_deleted = True
    comment.save(update_fields=["is_deleted"])
    return JsonResponse({"ok": True})


@login_required
@require_POST
def toggle_save(request, pk):
    post = get_object_or_404(Post, pk=pk)
    saved, created = SavedPost.objects.get_or_create(post=post, user=request.user)
    if not created:
        saved.delete()
    return JsonResponse({"saved": created})


@login_required
def saved_posts(request):
    items = (
        SavedPost.objects.filter(user=request.user)
        .select_related("post__author__profile")
        .prefetch_related("post__media")
    )
    return render(
        request,
        "feed/saved.html",
        {"items": items, **_user_post_flags(request.user)},
    )


@login_required
@require_POST
def share_post(request, pk):
    original = get_object_or_404(Post, pk=pk)
    if not original.can_view(request.user):
        return JsonResponse({"error": "forbidden"}, status=403)
    content = (request.POST.get("content") or "").strip()
    share = Post.objects.create(
        author=request.user,
        content=content,
        kind="share",
        privacy=request.POST.get("privacy", "public"),
        shared_from=original,
    )
    if original.author != request.user:
        notify(original.author, request.user, "share", post=original)
    messages.success(request, "Post shared to your feed.")
    return redirect("feed:post_detail", pk=share.pk)


@login_required
@require_POST
def report_post(request, pk):
    post = get_object_or_404(Post, pk=pk)
    form = ReportForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Please choose a reason.")
        return redirect("feed:post_detail", pk=pk)
    report = form.save(commit=False)
    report.reporter = request.user
    report.post = post
    report.save()
    messages.success(request, "Thanks — our moderators will review this post.")
    return redirect("feed:post_detail", pk=pk)


def hashtag_feed(request, name):
    from .models import Hashtag

    tag = get_object_or_404(Hashtag, name=name.lower())
    qs = _visible_posts(request.user).filter(hashtags=tag, privacy="public")
    paginator = Paginator(qs, 10)
    page = paginator.get_page(request.GET.get("page"))
    return render(
        request,
        "feed/hashtag.html",
        {"tag": tag, "posts": page, "page_obj": page, **_user_post_flags(request.user)},
    )


def reels(request):
    qs = _visible_posts(request.user).filter(kind__in=["video", "reel"], privacy="public")
    return render(request, "feed/reels.html", {"reels": qs[:30]})
