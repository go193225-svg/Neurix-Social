from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import Block, EmailVerificationToken, Follow, Profile, User


class ProfileInline(admin.StackedInline):
    model = Profile
    can_delete = False


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    inlines = [ProfileInline]
    list_display = ("username", "email", "is_owner", "email_verified", "is_active", "date_joined")
    list_filter = ("is_owner", "is_active", "email_verified", "is_staff")
    search_fields = ("username", "email", "first_name", "last_name")
    fieldsets = BaseUserAdmin.fieldsets + (
        ("NEURIX", {"fields": ("email_verified", "is_owner", "last_seen")}),
    )


admin.site.register(Follow)
admin.site.register(Block)
admin.site.register(EmailVerificationToken)
admin.site.site_header = "NEURIX Social Administration"
admin.site.site_title = "NEURIX Social"
admin.site.index_title = "Platform control — MALIK HAFEEZ"
