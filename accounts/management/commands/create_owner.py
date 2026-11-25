"""Create (or promote) the protected platform-owner account.

Usage:
    python manage.py create_owner --username malikhafeez --email owner@neurix.social

The owner role can only be created through this management command or by a
superuser in the Django admin — never through a public form or API.
"""
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from accounts.models import Profile, User


class Command(BaseCommand):
    help = "Create or promote the NEURIX Social platform owner (MALIK HAFEEZ)."

    def add_arguments(self, parser):
        parser.add_argument("--username", default="malikhafeez")
        parser.add_argument("--email", default="owner@neurix.social")
        parser.add_argument("--password", default=None)
        parser.add_argument("--display-name", default="Malik Hafeez")

    @transaction.atomic
    def handle(self, *args, **options):
        username = options["username"]
        email = options["email"]
        password = options["password"]

        user = User.objects.filter(username=username).first()
        if user is None:
            if not password:
                raise CommandError(
                    "Account does not exist. Pass --password to create it."
                )
            user = User(username=username, email=email)
            user.set_password(password)
            self.stdout.write(self.style.WARNING(f"Creating owner account '{username}'…"))
        else:
            self.stdout.write(self.style.WARNING(f"Promoting existing account '{username}'…"))

        user.email = email
        user.is_owner = True
        user.is_superuser = True
        user.is_staff = True
        user.is_active = True
        user.email_verified = True
        user.save()

        Profile.objects.get_or_create(
            user=user, defaults={"display_name": options["display_name"]}
        )

        self.stdout.write(
            self.style.SUCCESS(
                f"✓ Owner ready: {user.username} <{user.email}>\n"
                f"  is_owner={user.is_owner} is_superuser={user.is_superuser} is_staff={user.is_staff}\n"
                f"  Sign in at /login/ and open /dashboard/"
            )
        )
