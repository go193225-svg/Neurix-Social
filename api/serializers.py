from rest_framework import serializers

from accounts.models import Profile, User
from communities.models import Group, Page
from feed.models import Comment, Post, PostMedia
from messaging.models import Conversation, Message
from stories.models import Story


class ProfileSerializer(serializers.ModelSerializer):
    avatar_url = serializers.ReadOnlyField()
    cover_url = serializers.ReadOnlyField()

    class Meta:
        model = Profile
        fields = ("display_name", "bio", "location", "website", "avatar_url", "cover_url", "is_private")


class UserSerializer(serializers.ModelSerializer):
    profile = ProfileSerializer(read_only=True)
    display = serializers.ReadOnlyField()
    is_online = serializers.ReadOnlyField()

    class Meta:
        model = User
        fields = ("id", "username", "display", "is_online", "profile", "date_joined")
        read_only_fields = fields


class PostMediaSerializer(serializers.ModelSerializer):
    url = serializers.SerializerMethodField()

    class Meta:
        model = PostMedia
        fields = ("id", "url", "media_type", "order")

    def get_url(self, obj):
        request = self.context.get("request")
        url = obj.file.url
        return request.build_absolute_uri(url) if request else url


class CommentSerializer(serializers.ModelSerializer):
    author = UserSerializer(read_only=True)

    class Meta:
        model = Comment
        fields = ("id", "author", "content", "parent", "created_at")
        read_only_fields = ("id", "author", "created_at")


class PostSerializer(serializers.ModelSerializer):
    author = UserSerializer(read_only=True)
    media = PostMediaSerializer(many=True, read_only=True)
    like_count = serializers.ReadOnlyField()
    comment_count = serializers.ReadOnlyField()
    hashtags = serializers.SlugRelatedField(many=True, read_only=True, slug_field="name")

    class Meta:
        model = Post
        fields = (
            "id", "author", "content", "kind", "privacy", "media",
            "like_count", "comment_count", "hashtags", "created_at", "is_edited",
        )
        read_only_fields = ("id", "author", "kind", "created_at", "is_edited")


class StorySerializer(serializers.ModelSerializer):
    author = UserSerializer(read_only=True)
    file_url = serializers.SerializerMethodField()

    class Meta:
        model = Story
        fields = ("id", "author", "file_url", "media_type", "caption", "privacy", "created_at", "expires_at")

    def get_file_url(self, obj):
        request = self.context.get("request")
        return request.build_absolute_uri(obj.file.url) if request else obj.file.url


class MessageSerializer(serializers.ModelSerializer):
    sender = UserSerializer(read_only=True)

    class Meta:
        model = Message
        fields = ("id", "sender", "body", "created_at", "is_edited", "is_deleted")
        read_only_fields = ("id", "sender", "created_at", "is_edited", "is_deleted")


class ConversationSerializer(serializers.ModelSerializer):
    participants = UserSerializer(many=True, read_only=True)
    display_title = serializers.ReadOnlyField()

    class Meta:
        model = Conversation
        fields = ("id", "kind", "title", "display_title", "participants", "updated_at")


class GroupSerializer(serializers.ModelSerializer):
    member_count = serializers.ReadOnlyField()

    class Meta:
        model = Group
        fields = ("id", "name", "slug", "description", "privacy", "member_count", "created_at")


class PageSerializer(serializers.ModelSerializer):
    follower_count = serializers.ReadOnlyField()

    class Meta:
        model = Page
        fields = ("id", "name", "slug", "description", "category", "follower_count", "created_at")
