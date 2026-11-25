from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.models import Block, Follow, User
from communities.models import Group, Page
from feed.models import Comment, Post, Report
from messaging.models import Conversation, Message
from stories.models import Story


def staff_required(view):
    return login_required(user_passes_test(lambda u: u.is_staff or u.is_owner)(view))


@staff_required
def overview(request):
    now = timezone.now()
    week_ago = now - timedelta(days=7)
    stats = {
        "total_users": User.objects.count(),
        "new_users_week": User.objects.filter(date_joined__gte=week_ago).count(),
        "active_users": User.objects.filter(last_seen__gte=now - timedelta(minutes=15)).count(),
        "total_posts": Post.objects.filter(is_deleted=False).count(),
        "posts_week": Post.objects.filter(created_at__gte=week_ago, is_deleted=False).count(),
        "total_comments": Comment.objects.filter(is_deleted=False).count(),
        "open_reports": Report.objects.filter(status="open").count(),
        "total_groups": Group.objects.count(),
        "total_pages": Page.objects.count(),
        "total_messages": Message.objects.filter(is_deleted=False).count(),
        "active_stories": Story.active().count(),
        "total_friendships": Follow.objects.count(),
    }
    recent_users = User.objects.select_related("profile").order_by("-date_joined")[:8]
    recent_reports = Report.objects.select_related("reporter", "post").order_by("-created_at")[:8]
    top_posts = (
        Post.objects.filter(is_deleted=False)
        .annotate(score=Count("reactions") + Count("comments"))
        .order_by("-score")[:5]
    )
    return render(
        request,
        "dashboard/overview.html",
        {
            "stats": stats,
            "recent_users": recent_users,
            "recent_reports": recent_reports,
            "top_posts": top_posts,
        },
    )


@staff_required
def users(request):
    q = (request.GET.get("q") or "").strip()
    qs = User.objects.select_related("profile").order_by("-date_joined")
    if q:
        qs = qs.filter(Q(username__icontains=q) | Q(email__icontains=q))
    paginator = Paginator(qs, 25)
    page = paginator.get_page(request.GET.get("page"))
    return render(request, "dashboard/users.html", {"users": page, "page_obj": page, "q": q})


@staff_required
@require_POST
def toggle_user_active(request, pk):
    user = get_object_or_404(User, pk=pk)
    if user.is_owner:
        messages.error(request, "The owner account cannot be deactivated.")
        return redirect("dashboard:users")
    user.is_active = not user.is_active
    user.save(update_fields=["is_active"])
    messages.success(request, f"{user.username} is now {'active' if user.is_active else 'suspended'}.")
    return redirect("dashboard:users")


@staff_required
@require_POST
def toggle_user_staff(request, pk):
    """Grant/revoke staff. The owner role itself is NEVER grantable here."""
    if not request.user.is_owner:
        messages.error(request, "Only the platform owner can change staff roles.")
        return redirect("dashboard:users")
    user = get_object_or_404(User, pk=pk)
    if user.is_owner:
        messages.error(request, "The owner role is protected and cannot be changed.")
        return redirect("dashboard:users")
    user.is_staff = not user.is_staff
    user.save(update_fields=["is_staff"])
    messages.success(request, f"{user.username} staff access {'granted' if user.is_staff else 'revoked'}.")
    return redirect("dashboard:users")


@staff_required
def posts(request):
    qs = Post.objects.select_related("author").order_by("-created_at")
    if request.GET.get("reported") == "1":
        qs = qs.filter(reports__isnull=False).distinct()
    paginator = Paginator(qs, 25)
    page = paginator.get_page(request.GET.get("page"))
    return render(request, "dashboard/posts.html", {"posts": page, "page_obj": page})


@staff_required
@require_POST
def moderate_post(request, pk):
    post = get_object_or_404(Post, pk=pk)
    action = request.POST.get("action")
    if action == "delete":
        post.is_deleted = True
        post.save(update_fields=["is_deleted"])
        messages.success(request, "Post removed.")
    elif action == "restore":
        post.is_deleted = False
        post.save(update_fields=["is_deleted"])
        messages.success(request, "Post restored.")
    return redirect(request.META.get("HTTP_REFERER", "/dashboard/posts/"))


@staff_required
def reports(request):
    status = request.GET.get("status", "open")
    qs = Report.objects.select_related("reporter", "post", "reported_user").order_by("-created_at")
    if status in dict(Report.STATUS):
        qs = qs.filter(status=status)
    paginator = Paginator(qs, 25)
    page = paginator.get_page(request.GET.get("page"))
    return render(request, "dashboard/reports.html", {"reports": page, "page_obj": page, "status": status})


@staff_required
@require_POST
def resolve_report(request, pk):
    report = get_object_or_404(Report, pk=pk)
    action = request.POST.get("action", "resolved")
    if action == "delete_post" and report.post:
        report.post.is_deleted = True
        report.post.save(update_fields=["is_deleted"])
        action = "resolved"
    if action in ("resolved", "dismissed", "reviewing"):
        report.status = action
        report.resolved_at = timezone.now() if action in ("resolved", "dismissed") else None
        report.save(update_fields=["status", "resolved_at"])
        messages.success(request, f"Report marked {action}.")
    return redirect("dashboard:reports")


@staff_required
def groups(request):
    qs = Group.objects.select_related("owner").annotate(members=Count("memberships")).order_by("-created_at")
    paginator = Paginator(qs, 25)
    page = paginator.get_page(request.GET.get("page"))
    return render(request, "dashboard/groups.html", {"groups": page, "page_obj": page})


@staff_required
@require_POST
def delete_group(request, pk):
    group = get_object_or_404(Group, pk=pk)
    group.delete()
    messages.success(request, "Group deleted.")
    return redirect("dashboard:groups")


@staff_required
def pages(request):
    qs = Page.objects.select_related("owner").annotate(follower_total=Count("followers")).order_by("-created_at")
    paginator = Paginator(qs, 25)
    page = paginator.get_page(request.GET.get("page"))
    return render(request, "dashboard/pages.html", {"pages": page, "page_obj": page})


@staff_required
@require_POST
def delete_page(request, pk):
    page = get_object_or_404(Page, pk=pk)
    page.delete()
    messages.success(request, "Page deleted.")
    return redirect("dashboard:pages")


@staff_required
def settings_view(request):
    if not request.user.is_owner:
        messages.error(request, "Only the platform owner can change platform settings.")
        return redirect("dashboard:overview")
    return render(request, "dashboard/settings.html")
