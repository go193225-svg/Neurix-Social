from django.db.models import Q
from rest_framework import viewsets
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.response import Response

from accounts.models import User
from communities.models import Group, Page
from feed.models import Reaction
from feed.views import _visible_posts
from messaging.models import Conversation, Message
from stories.models import Story

from .serializers import (
    CommentSerializer,
    ConversationSerializer,
    GroupSerializer,
    MessageSerializer,
    PageSerializer,
    PostSerializer,
    StorySerializer,
    UserSerializer,
)


@api_view(["GET"])
@permission_classes([IsAuthenticatedOrReadOnly])
def me(request):
    if not request.user.is_authenticated:
        return Response({"detail": "Authentication required."}, status=401)
    return Response(UserSerializer(request.user, context={"request": request}).data)


class PostViewSet(viewsets.ModelViewSet):
    serializer_class = PostSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get_queryset(self):
        return _visible_posts(self.request.user)

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)

    def perform_update(self, serializer):
        if serializer.instance.author != self.request.user:
            raise PermissionError("Not your post.")
        serializer.save(is_edited=True)

    def perform_destroy(self, instance):
        if instance.author != self.request.user and not self.request.user.is_owner:
            raise PermissionError("Not your post.")
        instance.is_deleted = True
        instance.save(update_fields=["is_deleted"])

    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def react(self, request, pk=None):
        post = self.get_object()
        kind = request.data.get("kind", "like")
        if kind not in dict(Reaction.KINDS):
            return Response({"error": "invalid kind"}, status=400)
        obj, created = Reaction.objects.get_or_create(
            post=post, user=request.user, defaults={"kind": kind}
        )
        if not created:
            if obj.kind == kind:
                obj.delete()
                return Response({"active": None, "count": post.reactions.count()})
            obj.kind = kind
            obj.save(update_fields=["kind"])
        return Response({"active": kind, "count": post.reactions.count()})

    @action(detail=True, methods=["get", "post"], permission_classes=[IsAuthenticatedOrReadOnly])
    def comments(self, request, pk=None):
        post = self.get_object()
        if request.method == "GET":
            qs = post.comments.filter(is_deleted=False)
            return Response(CommentSerializer(qs, many=True, context={"request": request}).data)
        ser = CommentSerializer(data=request.data, context={"request": request})
        ser.is_valid(raise_exception=True)
        ser.save(post=post, author=request.user)
        return Response(ser.data, status=201)


class UserViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = UserSerializer
    queryset = User.objects.select_related("profile").all()
    lookup_field = "username"

    @action(detail=False, methods=["get"], permission_classes=[IsAuthenticated])
    def search(self, request):
        q = request.query_params.get("q", "").strip()
        qs = self.get_queryset()
        if q:
            qs = qs.filter(
                Q(username__icontains=q) | Q(profile__display_name__icontains=q)
            )
        return Response(self.get_serializer(qs[:20], many=True).data)


class StoryViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = StorySerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get_queryset(self):
        return Story.active().select_related("author__profile")


class ConversationViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = ConversationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Conversation.objects.filter(participants=self.request.user).prefetch_related(
            "participants__profile"
        )

    @action(detail=True, methods=["get", "post"])
    def messages(self, request, pk=None):
        convo = self.get_object()
        if request.method == "GET":
            qs = convo.messages.filter(is_deleted=False)
            return Response(MessageSerializer(qs, many=True, context={"request": request}).data)
        body = (request.data.get("body") or "").strip()
        if not body:
            return Response({"error": "body required"}, status=400)
        msg = Message.objects.create(conversation=convo, sender=request.user, body=body)
        convo.save(update_fields=["updated_at"])
        return Response(MessageSerializer(msg, context={"request": request}).data, status=201)


class GroupViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = GroupSerializer
    queryset = Group.objects.all()
    lookup_field = "slug"


class PageViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = PageSerializer
    queryset = Page.objects.all()
    lookup_field = "slug"


@api_view(["GET"])
def health(request):
    return Response({"status": "ok", "platform": "NEURIX Social", "owner": "MALIK HAFEEZ"})
