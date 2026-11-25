from django.contrib import admin

from .models import Story, StoryReaction, StoryView

admin.site.register(Story)
admin.site.register(StoryView)
admin.site.register(StoryReaction)
