from django.contrib import admin

from .models import (
    Group,
    GroupMembership,
    GroupPost,
    Page,
    PageAdmin,
    PageFollower,
    PagePost,
)

admin.site.register(Group)
admin.site.register(GroupMembership)
admin.site.register(GroupPost)
admin.site.register(Page)
admin.site.register(PageFollower)
admin.site.register(PageAdmin)
admin.site.register(PagePost)
