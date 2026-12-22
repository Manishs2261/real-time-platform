

import json
from autobahn.exception import Disconnected
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from .models import Meeting

class MeetingConsumer(AsyncWebsocketConsumer):

    async def connect(self):
        self.room_id = self.scope["url_route"]["kwargs"]["room_id"]
        self.room_group_name = f"meeting_{self.room_id}"
        self.is_connected = False

        meeting_exists = await self.is_meeting_active(self.room_id)
        if not meeting_exists:
            await self.close()
            return

        # Join the room group
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name,
        )

        await self.accept()
        self.is_connected = True

        # Tell others in the room someone joined
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "room_event",
                "sender_channel": self.channel_name,
                "payload": {
                    "type": "user_joined",
                    "message": "A participant joined the meeting.",
                },
            },
        )

    async def disconnect(self, close_code):
        if not getattr(self, "is_connected", False):
            return

        self.is_connected = False

        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name,
        )

        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "room_event",
                "sender_channel": self.channel_name,
                "payload": {
                    "type": "user_left",
                    "message": "A participant left the meeting.",
                },
            },
        )



    async def receive(self, text_data):
        data = json.loads(text_data)


        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "room_event",
                "sender_channel": self.channel_name,
                "payload":data,
            },
        )

    async def room_event(self,event):
        if not getattr(self, "is_connected",False):
            return

        payload = event["payload"]

        # Don't echo WebRTC signals / join-leave notices back to the sender
        if (
            event["sender_channel"] == self.channel_name
            and payload.get("type") != "chat"
        ):
            return

        try:
            await self.send(text_data=json.dumps(payload))
        except Disconnected:
            pass

   

    @database_sync_to_async
    def is_meeting_active(self,room_id):
        return Meeting.objects.filter(room_id = room_id,is_active = True).exists()


