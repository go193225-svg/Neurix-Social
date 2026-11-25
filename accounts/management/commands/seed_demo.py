"""OPTIONAL development helper — populate a fresh database with sample content.

This is a *developer convenience* for previewing the UI. It is NOT part of the
product: the live platform never generates fake users, fake notifications or
hardcoded feed data. Everything it creates is a real row in the real database,
created through the same models the app uses.

Usage:
    python manage.py seed_demo            # create sample data
    python manage.py seed_demo --wipe     # remove it again
"""
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import Follow, Profile, User
from feed.models import Comment, Post, Reaction

DEMO_PASSWORD = "NeurixDemo2026"

PEOPLE = [
    ("ayesha.khan", "Ayesha Khan", "Product designer. Purple is a lifestyle.", "Karachi, Pakistan"),
    ("daniyal.raza", "Daniyal Raza", "Backend engineer · Django & Go", "Lahore, Pakistan"),
    ("sana.malik", "Sana Malik", "Photographer chasing golden hour.", "Islamabad, Pakistan"),
    ("omar.farooq", "Omar Farooq", "Building things on the internet.", "Dubai, UAE"),
    ("hira.noor", "Hira Noor", "Writer. Coffee. Repeat.", "Karachi, Pakistan"),
]

POSTS = [
    ("ayesha.khan", "Shipped a new design system today — deep black, royal purple, and a lot of glass. "
                    "Feels good to see it finally live. #design #ui"),
    ("daniyal.raza", "Reminder: your database indexes are only as good as the queries you actually run. "
                     "Spent the morning deleting three that did nothing. #django #performance"),
    ("sana.malik", "Golden hour on the rooftop. Sometimes the city just gives you the shot. #photography"),
    ("omar.farooq", "Hot take: the best productivity tool is still a blank page and 30 minutes of silence. #focus"),
    ("hira.noor", "Started writing again after six months. Turns out the words were waiting the whole time. #writing"),
    ("ayesha.khan", "Glassmorphism is back and honestly? I never left. #design #ui"),
]

COMMENTS = [
    ("daniyal.raza", "This looks incredible — the purple really pops."),
    ("sana.malik", "Saving this for inspiration."),
    ("hira.noor", "Beautiful work."),
]


class Command(BaseCommand):
    help = "OPTIONAL: seed the database with sample users and posts for UI preview."

    def add_arguments(self, parser):
        parser.add_argument("--wipe", action="store_true", help="Delete the demo data instead.")

    @transaction.atomic
    def handle(self, *args, **options):
        usernames = [u for u, *_ in PEOPLE]

        if options["wipe"]:
            deleted, _ = User.objects.filter(username__in=usernames).delete()
            self.stdout.write(self.style.SUCCESS(f"Removed demo data ({deleted} rows)."))
            return

        users = {}
        for username, display, bio, location in PEOPLE:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={"email": f"{username}@neurix.demo"},
            )
            if created:
                user.set_password(DEMO_PASSWORD)
                user.email_verified = True
                user.save()
            profile, _ = Profile.objects.get_or_create(user=user)
            profile.display_name = display
            profile.bio = bio
            profile.location = location
            profile.save()
            users[username] = user

        # Everyone follows everyone (a small, dense demo graph).
        for a in users.values():
            for b in users.values():
                if a != b:
                    Follow.objects.get_or_create(follower=a, following=b)

        created_posts = []
        for username, body in POSTS:
            post = Post.objects.create(author=users[username], content=body, privacy="public")
            created_posts.append(post)

        for i, post in enumerate(created_posts):
            for username in usernames[: (i % 4) + 1]:
                Reaction.objects.get_or_create(post=post, user=users[username], defaults={"kind": "like"})
            if i % 2 == 0:
                author, text = COMMENTS[i % len(COMMENTS)]
                Comment.objects.create(post=post, author=users[author], content=text)

        self.stdout.write(
            self.style.SUCCESS(
                f"✓ Seeded {len(users)} demo users, {len(created_posts)} posts, "
                f"reactions and comments.\n"
                f"  Demo password for all sample accounts: {DEMO_PASSWORD}\n"
                f"  Remove later with: python manage.py seed_demo --wipe"
            )
        )
