"""End-to-end smoke test for NEURIX Social.

Runs real HTTP requests through Django's test client against a throwaway
database, exercising every major feature. Run with:

    python manage.py test --settings=neurix.settings  (or)
    python smoke_test.py
"""
import os
import sys

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "neurix.settings")

import django  # noqa: E402

django.setup()

from django.test import Client  # noqa: E402
from django.test.utils import setup_test_environment, teardown_test_environment  # noqa: E402
from django.test.runner import DiscoverRunner  # noqa: E402

setup_test_environment()
runner = DiscoverRunner(verbosity=0, interactive=False)
old_config = runner.setup_databases()

PASS, FAIL = [], []


def check(name, cond, detail=""):
    if cond:
        PASS.append(name)
        print(f"  ✓ {name}")
    else:
        FAIL.append((name, detail))
        print(f"  ✗ {name}  {detail}")


try:
    from accounts.models import User, Profile, Follow, Block
    from feed.models import Post, Comment, Reaction, SavedPost, Report, Hashtag
    from social.models import FriendRequest, Friendship
    from messaging.models import Conversation, Message
    from stories.models import Story, StoryView
    from notifications.models import Notification
    from communities.models import Group, GroupMembership, GroupPost, Page, PageFollower, PagePost

    print("\n=== 1. Registration & auth ===")
    c1 = Client()
    r = c1.post("/register/", {
        "username": "malikhafeez", "email": "owner@neurix.social",
        "first_name": "Malik", "last_name": "Hafeez",
        "password1": "NeurixStrong!2026", "password2": "NeurixStrong!2026",
    }, follow=True)
    check("register owner", r.status_code == 200, r.status_code)
    owner = User.objects.filter(username="malikhafeez").first()
    check("user created", owner is not None)
    check("profile auto-created", owner and Profile.objects.filter(user=owner).exists())
    check("logged in after register", c1.session.get("_auth_user_id") == str(owner.pk))

    c2 = Client()
    c2.post("/register/", {
        "username": "ayesha", "email": "ayesha@example.com",
        "first_name": "Ayesha", "last_name": "Khan",
        "password1": "NeurixStrong!2026", "password2": "NeurixStrong!2026",
    })
    ayesha = User.objects.get(username="ayesha")
    check("second user created", ayesha is not None)

    c3 = Client()
    c3.post("/register/", {
        "username": "bilal", "email": "bilal@example.com",
        "password1": "NeurixStrong!2026", "password2": "NeurixStrong!2026",
    })
    bilal = User.objects.get(username="bilal")

    # duplicate email rejected
    c4 = Client()
    r = c4.post("/register/", {
        "username": "dupe", "email": "ayesha@example.com",
        "password1": "NeurixStrong!2026", "password2": "NeurixStrong!2026",
    })
    check("duplicate email rejected", not User.objects.filter(username="dupe").exists())

    # login by email
    c5 = Client()
    r = c5.post("/login/", {"username": "ayesha@example.com", "password": "NeurixStrong!2026"}, follow=True)
    check("login by email works", c5.session.get("_auth_user_id") == str(ayesha.pk))

    # bad password
    c6 = Client()
    c6.post("/login/", {"username": "ayesha", "password": "wrong"})
    check("bad password rejected", c6.session.get("_auth_user_id") is None)

    print("\n=== 2. Posts, reactions, comments ===")
    r = c1.post("/feed/create/", {"content": "Welcome to NEURIX Social! #neurix #launch", "privacy": "public"}, follow=True)
    check("create post", r.status_code == 200, r.status_code)
    post = Post.objects.filter(author=owner).first()
    check("post saved", post is not None)
    check("hashtags extracted", post and set(post.hashtags.values_list("name", flat=True)) == {"neurix", "launch"})

    r = c2.post(f"/feed/p/{post.pk}/react/", {"kind": "love"})
    check("react endpoint", r.status_code == 200 and r.json()["active"] == "love", r.content[:120])
    check("reaction stored", Reaction.objects.filter(post=post, user=ayesha, kind="love").exists())

    r = c2.post(f"/feed/p/{post.pk}/react/", {"kind": "love"})
    check("react toggles off", r.json()["active"] is None)

    r = c2.post(f"/feed/p/{post.pk}/comment/", {"content": "This looks incredible!"})
    check("comment created", r.status_code == 200 and Comment.objects.filter(post=post, author=ayesha).exists())
    comment = Comment.objects.filter(post=post, author=ayesha).first()

    r = c3.post(f"/feed/p/{post.pk}/comment/", {"content": "Replying!", "parent": comment.pk})
    check("reply created", Comment.objects.filter(parent=comment).exists())

    r = c2.post(f"/feed/p/{post.pk}/save/")
    check("save post", r.json()["saved"] is True and SavedPost.objects.filter(post=post, user=ayesha).exists())
    r = c2.post(f"/feed/p/{post.pk}/save/")
    check("unsave post", r.json()["saved"] is False)

    r = c2.post(f"/feed/p/{post.pk}/share/", {"content": "Sharing this", "privacy": "public"}, follow=True)
    check("share creates post", Post.objects.filter(shared_from=post, author=ayesha).exists())

    r = c3.post(f"/feed/p/{post.pk}/report/", {"reason": "spam", "details": "test"}, follow=True)
    check("report created", Report.objects.filter(post=post, reporter=bilal).exists())

    # notifications generated
    check("like notification", Notification.objects.filter(recipient=owner, kind="like").exists())
    check("comment notification", Notification.objects.filter(recipient=owner, kind="comment").exists())

    print("\n=== 3. Privacy enforcement ===")
    r = c1.post("/feed/create/", {"content": "Secret private post", "privacy": "private"}, follow=True)
    priv = Post.objects.filter(content="Secret private post").first()
    check("private post created", priv is not None)
    r = c2.get(f"/feed/p/{priv.pk}/", follow=True)
    check("private post hidden from others", "permission" in r.content.decode().lower() or r.redirect_chain)

    print("\n=== 4. Friends & follows ===")
    r = c2.post(f"/social/request/{owner.username}/", follow=True)
    fr = FriendRequest.objects.filter(sender=ayesha, receiver=owner).first()
    check("friend request sent", fr is not None and fr.status == "pending")
    r = c1.post(f"/social/request/{fr.pk}/accept/", follow=True)
    fr.refresh_from_db()
    check("friend request accepted", fr.status == "accepted")
    check("friendship created", Friendship.are_friends(owner, ayesha))

    r = c3.post(f"/social/follow/{owner.username}/")
    check("follow works", r.json()["following"] is True and Follow.objects.filter(follower=bilal, following=owner).exists())
    r = c3.post(f"/social/follow/{owner.username}/")
    check("unfollow works", r.json()["following"] is False)

    r = c3.post(f"/social/block/{ayesha.username}/", follow=True)
    check("block works", Block.objects.filter(blocker=bilal, blocked=ayesha).exists())
    r = c3.post(f"/social/unblock/{ayesha.username}/", follow=True)
    check("unblock works", not Block.objects.filter(blocker=bilal, blocked=ayesha).exists())

    print("\n=== 5. Messaging ===")
    r = c1.get(f"/messages/new/{ayesha.username}/", follow=True)
    convo = Conversation.objects.filter(kind="direct", participants=owner).filter(participants=ayesha).first()
    check("direct conversation created", convo is not None)
    r = c1.post(f"/messages/{convo.pk}/send/", {"body": "Hey Ayesha!"})
    check("message sent", r.status_code == 200 and Message.objects.filter(conversation=convo, body="Hey Ayesha!").exists())
    msg = Message.objects.filter(conversation=convo).first()
    r = c2.get(f"/messages/{convo.pk}/")
    check("recipient can open conversation", r.status_code == 200)
    check("message marked read", msg.read_by.filter(pk=ayesha.pk).exists())
    r = c1.post(f"/messages/message/{msg.pk}/edit/", {"body": "Hey Ayesha! (edited)"})
    check("message edit", r.status_code == 200 and Message.objects.get(pk=msg.pk).is_edited)
    r = c1.post(f"/messages/message/{msg.pk}/delete/")
    check("message delete", Message.objects.get(pk=msg.pk).is_deleted)

    # unauthorized access
    r = c3.get(f"/messages/{convo.pk}/", follow=True)
    check("non-participant blocked from conversation", r.redirect_chain)

    print("\n=== 6. Stories ===")
    from django.core.files.uploadedfile import SimpleUploadedFile
    png = (b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06"
           b"\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05\x00"
           b"\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82")
    f = SimpleUploadedFile("story.png", png, content_type="image/png")
    r = c1.post("/stories/create/", {"file": f, "caption": "Hello", "privacy": "public"}, follow=True)
    story = Story.objects.filter(author=owner).first()
    check("story created", story is not None)
    check("story expires in 24h", story and story.is_active)
    r = c2.get(f"/stories/{story.pk}/")
    check("story viewable", r.status_code == 200)
    check("story view recorded", StoryView.objects.filter(story=story, viewer=ayesha).exists())
    r = c2.post(f"/stories/{story.pk}/react/", {"emoji": "🔥"})
    check("story reaction", r.status_code == 200)

    print("\n=== 7. Groups & pages ===")
    r = c1.post("/communities/groups/new/", {"name": "NEURIX Builders", "description": "Builders", "privacy": "public"}, follow=True)
    group = Group.objects.filter(name="NEURIX Builders").first()
    check("group created", group is not None)
    check("owner is group owner", GroupMembership.objects.filter(group=group, user=owner, role="owner").exists())
    r = c2.post(f"/communities/groups/{group.slug}/join/", follow=True)
    check("join group", GroupMembership.objects.filter(group=group, user=ayesha).exists())
    r = c2.post(f"/communities/groups/{group.slug}/post/", {"content": "First group post"}, follow=True)
    check("group post", GroupPost.objects.filter(group=group, author=ayesha).exists())
    r = c3.post(f"/communities/groups/{group.slug}/post/", {"content": "Not a member"}, follow=True)
    check("non-member cannot post", not GroupPost.objects.filter(group=group, author=bilal).exists())

    r = c1.post("/communities/pages/new/", {"name": "NEURIX Official", "category": "Technology"}, follow=True)
    page = Page.objects.filter(name="NEURIX Official").first()
    check("page created", page is not None)
    r = c2.post(f"/communities/pages/{page.slug}/follow/", follow=True)
    check("follow page", PageFollower.objects.filter(page=page, user=ayesha).exists())
    r = c1.post(f"/communities/pages/{page.slug}/post/", {"content": "Page announcement"}, follow=True)
    check("page post by admin", PagePost.objects.filter(page=page).exists())
    r = c2.post(f"/communities/pages/{page.slug}/post/", {"content": "Not admin"}, follow=True)
    check("non-admin cannot post to page", PagePost.objects.filter(page=page, author=ayesha).count() == 0)

    print("\n=== 8. Search ===")
    r = c2.get("/social/search/?q=neurix")
    body = r.content.decode()
    check("search finds post", "Welcome to NEURIX" in body)
    check("search finds hashtag", "#neurix" in body or "neurix" in body)
    r = c2.get("/social/search/?q=malik")
    check("search finds person", "malikhafeez" in r.content.decode())

    print("\n=== 9. Admin dashboard & owner protection ===")
    r = c2.get("/dashboard/", follow=True)
    check("non-staff blocked from dashboard", r.redirect_chain or r.status_code == 302)

    owner.is_owner = True
    owner.is_superuser = True
    owner.is_staff = True
    owner.save()
    c1.force_login(owner)
    r = c1.get("/dashboard/")
    check("owner can open dashboard", r.status_code == 200, r.status_code)
    r = c1.get("/dashboard/users/")
    check("user management page", r.status_code == 200)
    r = c1.get("/dashboard/reports/")
    check("reports page", r.status_code == 200)
    r = c1.get("/dashboard/posts/")
    check("post moderation page", r.status_code == 200)

    # owner cannot be suspended
    r = c1.post(f"/dashboard/users/{owner.pk}/toggle-active/", follow=True)
    owner.refresh_from_db()
    check("owner cannot be suspended", owner.is_active)

    # staff cannot grant owner
    r = c1.post(f"/dashboard/users/{ayesha.pk}/toggle-staff/", follow=True)
    ayesha.refresh_from_db()
    check("owner can grant staff", ayesha.is_staff)
    check("staff grant does not grant owner", not ayesha.is_owner)

    # non-owner staff cannot grant staff
    c2.force_login(ayesha)
    r = c2.post(f"/dashboard/users/{bilal.pk}/toggle-staff/", follow=True)
    bilal.refresh_from_db()
    check("staff cannot grant staff", not bilal.is_staff)

    # owner role cannot be set via model without superuser
    sneaky = User(username="sneaky", email="s@x.com", is_owner=True)
    sneaky.set_password("NeurixStrong!2026")
    sneaky.save()
    check("is_owner forces superuser", sneaky.is_superuser and sneaky.is_staff)

    print("\n=== 10. REST API ===")
    r = c1.get("/api/health/")
    check("api health", r.status_code == 200 and r.json()["platform"] == "NEURIX Social")
    r = c1.get("/api/posts/")
    check("api posts list", r.status_code == 200 and "results" in r.json())
    r = c1.get("/api/me/")
    check("api me", r.status_code == 200 and r.json()["username"] == "malikhafeez")
    r = c1.get("/api/users/search/?q=ayesha")
    check("api user search", r.status_code == 200 and len(r.json()) >= 1)
    r = c1.get(f"/api/conversations/{convo.pk}/messages/")
    check("api conversation messages", r.status_code == 200)

    print("\n=== 11. Public pages & anonymous access ===")
    anon = Client()
    r = anon.get("/")
    check("landing page", r.status_code == 200 and "NEURIX" in r.content.decode())
    r = anon.get("/feed/", follow=True)
    check("anon redirected from feed", r.redirect_chain)
    r = anon.get(f"/u/{owner.username}/")
    check("anon can view public profile", r.status_code == 200)
    r = anon.get(f"/feed/p/{post.pk}/")
    check("anon can view public post", r.status_code == 200)

    print("\n=== 12. Profile editing & settings ===")
    r = c1.post("/profile/edit/", {
        "display_name": "Malik Hafeez", "bio": "Founder of NEURIX",
        "location": "Lahore, Pakistan", "website": "https://neurix.social",
        "first_name": "Malik", "last_name": "Hafeez",
    }, follow=True)
    owner.profile.refresh_from_db()
    check("profile updated", owner.profile.bio == "Founder of NEURIX")
    r = c1.post("/settings/privacy/", follow=True)
    owner.profile.refresh_from_db()
    check("privacy toggled", owner.profile.is_private is True)
    r = c1.post("/settings/privacy/", follow=True)

    print("\n=== 13. CSRF protection ===")
    csrf_client = Client(enforce_csrf_checks=True)
    csrf_client.force_login(owner)
    r = csrf_client.post("/feed/create/", {"content": "no csrf", "privacy": "public"})
    check("CSRF enforced on POST", r.status_code == 403, r.status_code)

    print("\n=== 14. Template rendering (all pages) ===")
    pages = [
        "/feed/", "/feed/explore/", "/feed/reels/", "/feed/saved/",
        "/social/friends/", "/social/suggestions/", "/social/blocked/",
        "/messages/", "/notifications/", "/notifications/preferences/",
        "/communities/groups/", "/communities/pages/",
        f"/communities/groups/{group.slug}/", f"/communities/pages/{page.slug}/",
        f"/communities/pages/{page.slug}/insights/",
        f"/u/{owner.username}/", "/profile/edit/", "/settings/",
        f"/feed/tag/neurix/", f"/stories/{story.pk}/viewers/",
        "/dashboard/", "/dashboard/users/", "/dashboard/posts/",
        "/dashboard/reports/", "/dashboard/groups/", "/dashboard/pages/",
        "/dashboard/settings/",
    ]
    for url in pages:
        r = c1.get(url)
        check(f"GET {url}", r.status_code == 200, r.status_code)

finally:
    runner.teardown_databases(old_config)
    teardown_test_environment()

print("\n" + "=" * 60)
print(f"PASSED: {len(PASS)}   FAILED: {len(FAIL)}")
if FAIL:
    print("\nFailures:")
    for name, detail in FAIL:
        print(f"  - {name}: {detail}")
    sys.exit(1)
print("ALL CHECKS PASSED")
