from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer

from .models import Conversation, Message


class ChatConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        user = self.scope.get("user")
        if not user or not user.is_authenticated:
            await self.close()
            return
        self.user = user
        self.conversation_id = int(self.scope["url_route"]["kwargs"]["conversation_id"])
        if not await self._is_participant():
            await self.close()
            return
        self.group_name = f"chat_{self.conversation_id}"
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()
        await self.channel_layer.group_send(
            self.group_name,
            {"type": "presence", "user_id": user.pk, "name": user.display, "online": True},
        )

    async def disconnect(self, code):
        if hasattr(self, "group_name"):
            await self.channel_layer.group_send(
                self.group_name,
                {"type": "presence", "user_id": self.user.pk, "name": self.user.display, "online": False},
            )
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def receive_json(self, content, **kwargs):
        action = content.get("action")
        if action == "typing":
            await self.channel_layer.group_send(
                self.group_name,
                {
                    "type": "typing",
                    "user_id": self.user.pk,
                    "name": self.user.display,
                    "is_typing": content.get("is_typing", True),
                },
            )
        elif action == "read":
            await self._mark_read()
            await self.channel_layer.group_send(
                self.group_name,
                {"type": "read", "user_id": self.user.pk, "name": self.user.display},
            )

    async def chat_message(self, event):
        await self.send_json({"type": "message", "data": event["data"]})

    async def typing(self, event):
        if event["user_id"] != self.user.pk:
            await self.send_json(
                {"type": "typing", "user_id": event["user_id"], "name": event["name"], "is_typing": event["is_typing"]}
            )

    async def presence(self, event):
        if event["user_id"] != self.user.pk:
            await self.send_json(
                {"type": "presence", "user_id": event["user_id"], "name": event["name"], "online": event["online"]}
            )

    async def read(self, event):
        if event["user_id"] != self.user.pk:
            await self.send_json({"type": "read", "user_id": event["user_id"], "name": event["name"]})

    @database_sync_to_async
    def _is_participant(self):
        return Conversation.objects.filter(
            pk=self.conversation_id, participants=self.user
        ).exists()

    @database_sync_to_async
    def _mark_read(self):
        msgs = Message.objects.filter(conversation_id=self.conversation_id).exclude(sender=self.user)
        for m in msgs:
            m.read_by.add(self.user)
