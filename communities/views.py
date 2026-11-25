from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .models import (
    Group,
    GroupMembership,
    GroupPost,
    Page,
    PageAdmin,
    PageFollower,
    PagePost,
)


# ------------------------------------------------------------------ Groups
def group_list(request):
    q = (request.GET.get("q") or "").strip()
    groups = Group.objects.all()
    if q:
        groups = groups.filter(Q(name__icontains=q) | Q(description__icontains=q))
    paginator = Paginator(groups, 12)
    page = paginator.get_page(request.GET.get("page"))
    return render(request, "communities/groups.html", {"groups": page, "page_obj": page, "q": q})


@login_required
def group_create(request):
    if request.method == "POST":
        name = (request.POST.get("name") or "").strip()
        if not name:
            messages.error(request, "Group name is required.")
            return redirect("communities:group_create")
        group = Group.objects.create(
            name=name,
            description=(request.POST.get("description") or "")[:1000],
            rules=(request.POST.get("rules") or "")[:2000],
            privacy=request.POST.get("privacy", "public"),
            cover=request.FILES.get("cover"),
            owner=request.user,
        )
        GroupMembership.objects.create(group=group, user=request.user, role="owner")
        messages.success(request, f"Group “{group.name}” created.")
        return redirect("communities:group_detail", slug=group.slug)
    return render(request, "communities/group_create.html")


def group_detail(request, slug):
    group = get_object_or_404(Group.objects.select_related("owner__profile"), slug=slug)
    is_member = group.is_member(request.user)
    if group.privacy == "private" and not is_member and not group.is_admin(request.user):
        return render(request, "communities/group_private.html", {"group": group})
    posts = group.posts.filter(is_deleted=False).select_related("author__profile")
    members = group.memberships.select_related("user__profile")[:24]
    return render(
        request,
        "communities/group_detail.html",
        {
            "group": group,
            "posts": posts,
            "members": members,
            "is_member": is_member,
            "is_admin": group.is_admin(request.user),
        },
    )


@login_required
@require_POST
def group_join(request, slug):
    group = get_object_or_404(Group, slug=slug)
    GroupMembership.objects.get_or_create(group=group, user=request.user)
    messages.success(request, f"You joined {group.name}.")
    return redirect("communities:group_detail", slug=slug)


@login_required
@require_POST
def group_leave(request, slug):
    group = get_object_or_404(Group, slug=slug)
    if group.owner_id == request.user.pk:
        messages.error(request, "The group owner cannot leave. Transfer or delete the group.")
        return redirect("communities:group_detail", slug=slug)
    GroupMembership.objects.filter(group=group, user=request.user).delete()
    messages.info(request, f"You left {group.name}.")
    return redirect("communities:group_detail", slug=slug)


@login_required
@require_POST
def group_post(request, slug):
    group = get_object_or_404(Group, slug=slug)
    if not group.is_member(request.user):
        messages.error(request, "Join the group to post.")
        return redirect("communities:group_detail", slug=slug)
    content = (request.POST.get("content") or "").strip()
    if not content:
        messages.error(request, "Post cannot be empty.")
        return redirect("communities:group_detail", slug=slug)
    GroupPost.objects.create(group=group, author=request.user, content=content)
    messages.success(request, "Posted to the group.")
    return redirect("communities:group_detail", slug=slug)


@login_required
@require_POST
def group_delete_post(request, slug, pk):
    group = get_object_or_404(Group, slug=slug)
    post = get_object_or_404(GroupPost, pk=pk, group=group)
    if post.author != request.user and not group.is_admin(request.user):
        messages.error(request, "You can't delete this post.")
        return redirect("communities:group_detail", slug=slug)
    post.is_deleted = True
    post.save(update_fields=["is_deleted"])
    messages.success(request, "Post removed.")
    return redirect("communities:group_detail", slug=slug)


@login_required
@require_POST
def group_remove_member(request, slug, user_id):
    group = get_object_or_404(Group, slug=slug)
    if not group.is_admin(request.user):
        messages.error(request, "Only admins can remove members.")
        return redirect("communities:group_detail", slug=slug)
    GroupMembership.objects.filter(group=group, user_id=user_id).exclude(role="owner").delete()
    messages.success(request, "Member removed.")
    return redirect("communities:group_detail", slug=slug)


# ------------------------------------------------------------------ Pages
def page_list(request):
    q = (request.GET.get("q") or "").strip()
    pages = Page.objects.all()
    if q:
        pages = pages.filter(Q(name__icontains=q) | Q(description__icontains=q))
    paginator = Paginator(pages, 12)
    page = paginator.get_page(request.GET.get("page"))
    return render(request, "communities/pages.html", {"pages": page, "page_obj": page, "q": q})


@login_required
def page_create(request):
    if request.method == "POST":
        name = (request.POST.get("name") or "").strip()
        if not name:
            messages.error(request, "Page name is required.")
            return redirect("communities:page_create")
        page = Page.objects.create(
            name=name,
            description=(request.POST.get("description") or "")[:1000],
            category=(request.POST.get("category") or "")[:60],
            cover=request.FILES.get("cover"),
            owner=request.user,
        )
        PageAdmin.objects.create(page=page, user=request.user)
        PageFollower.objects.get_or_create(page=page, user=request.user)
        messages.success(request, f"Page “{page.name}” created.")
        return redirect("communities:page_detail", slug=page.slug)
    return render(request, "communities/page_create.html")


def page_detail(request, slug):
    page = get_object_or_404(Page.objects.select_related("owner__profile"), slug=slug)
    posts = page.posts.filter(is_deleted=False).select_related("author__profile")
    is_following = (
        request.user.is_authenticated
        and PageFollower.objects.filter(page=page, user=request.user).exists()
    )
    return render(
        request,
        "communities/page_detail.html",
        {
            "page": page,
            "posts": posts,
            "is_following": is_following,
            "is_admin": page.is_admin(request.user),
        },
    )


@login_required
@require_POST
def page_follow(request, slug):
    page = get_object_or_404(Page, slug=slug)
    obj, created = PageFollower.objects.get_or_create(page=page, user=request.user)
    if not created:
        obj.delete()
    messages.success(request, "Following." if created else "Unfollowed.")
    return redirect("communities:page_detail", slug=slug)


@login_required
@require_POST
def page_post(request, slug):
    page = get_object_or_404(Page, slug=slug)
    if not page.is_admin(request.user):
        messages.error(request, "Only page admins can publish.")
        return redirect("communities:page_detail", slug=slug)
    content = (request.POST.get("content") or "").strip()
    if not content:
        messages.error(request, "Post cannot be empty.")
        return redirect("communities:page_detail", slug=slug)
    PagePost.objects.create(page=page, author=request.user, content=content)
    messages.success(request, "Published to the page.")
    return redirect("communities:page_detail", slug=slug)


@login_required
@require_POST
def page_delete_post(request, slug, pk):
    page = get_object_or_404(Page, slug=slug)
    post = get_object_or_404(PagePost, pk=pk, page=page)
    if not page.is_admin(request.user):
        messages.error(request, "Only page admins can delete posts.")
        return redirect("communities:page_detail", slug=slug)
    post.is_deleted = True
    post.save(update_fields=["is_deleted"])
    messages.success(request, "Post removed.")
    return redirect("communities:page_detail", slug=slug)


@login_required
def page_insights(request, slug):
    page = get_object_or_404(Page, slug=slug)
    if not page.is_admin(request.user):
        messages.error(request, "Only page admins can view insights.")
        return redirect("communities:page_detail", slug=slug)
    return render(
        request,
        "communities/page_insights.html",
        {
            "page": page,
            "followers": page.follower_count,
            "posts": page.posts.filter(is_deleted=False).count(),
            "admins": page.admins.select_related("user__profile"),
        },
    )
