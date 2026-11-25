from django.contrib import admin

from .models import Comment, Hashtag, Post, PostMedia, Reaction, Report, SavedPost


class PostMediaInline(admin.TabularInline):
    model = PostMedia
    extra = 0


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ("id", "author", "kind", "privacy", "is_deleted", "created_at")
    list_filter = ("kind", "privacy", "is_deleted")
    search_fields = ("content", "author__username")
    inlines = [PostMediaInline]
    actions = ["soft_delete"]

    @admin.action(description="Soft-delete selected posts")
    def soft_delete(self, request, queryset):
        queryset.update(is_deleted=True)


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ("id", "reason", "reporter", "post", "status", "created_at")
    list_filter = ("status", "reason")


admin.site.register(Comment)
admin.site.register(Reaction)
admin.site.register(Hashtag)
admin.site.register(SavedPost)
