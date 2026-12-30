import json
import uuid
from autobahn.exception import Disconnected
from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer
from .models import Meeting, ChatMessage

ACTIVE_ROOMS = {}


class MeetingConsumer(AsyncWebsocketConsumer):

    async def connect(self):
        self.room_id = self.scope["url_route"]["kwargs"]["room_id"]
        self.room_group_name = f"meeting_{self.room_id}"
        self.is_connected = False
        self.user = self.scope.get("user")
        self.peer_id = uuid.uuid4().hex[:8]

        if not self.user or not self.user.is_authenticated:
            await self.close(code=4001)
            return

        meeting_info = await self.get_active_meeting_info(self.room_id)
        if meeting_info is None:
            await self.close(code=4004)
            return
        self.meeting_id, host_id = meeting_info

        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name,
        )
        await self.accept()
        self.is_connected = True

        display_name = self.user.first_name or self.user.email

        # 1. Get peers already in the room & saved chat history
        room_peers = ACTIVE_ROOMS.setdefault(self.room_id, {})
        existing_peers = [
            {
                "peer_id": peer["peer_id"],
                "user_id": peer["user_id"],
                "email": peer["email"],
                "name": peer["name"],
                "mic_on": peer["mic_on"],
                "cam_on": peer["cam_on"],
                "hand_raised": peer["hand_raised"],
            }
            for peer in room_peers.values()
        ]
        chat_history = await self.get_chat_history(self.meeting_id)

        # 2. Send peer_id, host status, existing participants, and chat history
        await self.send(text_data=json.dumps({
            "type": "room_joined",
            "your_peer_id": self.peer_id,
            "is_host": self.user.id == host_id,
            "participants": existing_peers,
            "chat_history": chat_history,
        }))

        # 3. Register ourselves in the room
        room_peers[self.peer_id] = {
            "peer_id": self.peer_id,
            "user_id": self.user.id,
            "email": self.user.email,
            "name": display_name,
            "mic_on": True,
            "cam_on": True,
            "hand_raised": False,
            "channel_name": self.channel_name,
        }

        # 4. Baaki sabko batao ki naya user join hua
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "room_event",
                "sender_channel": self.channel_name,
                "payload": {
                    "type": "user_joined",
                    "peer_id": self.peer_id,
                    "user_id": self.user.id,
                    "email": self.user.email,
                    "name": display_name,
                    "message": f"{display_name} joined the meeting.",
                },
            },
        )

    async def disconnect(self, close_code):
        if not getattr(self, "is_connected", False):
            return

        self.is_connected = False

        room_peers = ACTIVE_ROOMS.get(self.room_id)
        if room_peers and self.peer_id in room_peers:
            del room_peers[self.peer_id]
            if not room_peers:
                del ACTIVE_ROOMS[self.room_id]

        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name,
        )

        display_name = self.user.first_name or self.user.email

        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "room_event",
                "sender_channel": self.channel_name,
                "payload": {
                    "type": "user_left",
                    "peer_id": self.peer_id,
                    "user_id": self.user.id,
                    "email": self.user.email,
                    "name": display_name,
                    "message": f"{display_name} left the meeting.",
                },
            },
        )

    async def receive(self, text_data):
        data = json.loads(text_data)
        data["sender_peer_id"] = self.peer_id
        data["sender_id"] = self.user.id
        data["sender_email"] = self.user.email
        data["sender_name"] = self.user.first_name or self.user.email

        if data.get("type") == "chat":
            msg_text = (data.get("message") or "").strip()
            if not msg_text:
                return
            saved = await self.save_chat_message(self.meeting_id, self.user, msg_text)
            data["id"] = saved["id"]
            data["message"] = msg_text
            data["created_at"] = saved["created_at"]
        elif data.get("type") == "media_state":
            peer = ACTIVE_ROOMS.get(self.room_id, {}).get(self.peer_id)
            if peer:
                peer["mic_on"] = bool(data.get("mic_on", True))
                peer["cam_on"] = bool(data.get("cam_on", True))
        elif data.get("type") == "hand_state":
            peer = ACTIVE_ROOMS.get(self.room_id, {}).get(self.peer_id)
            if peer:
                peer["hand_raised"] = bool(data.get("hand_raised", False))

        target_peer_id = data.get("target_peer_id")

        # Targeted WebRTC signal -> sirf ek target peer ko bhejo
        if target_peer_id:
            target = ACTIVE_ROOMS.get(self.room_id, {}).get(target_peer_id)
            if target:
                await self.channel_layer.send(
                    target["channel_name"],
                    {
                        "type": "direct_signal",
                        "payload": data,
                    },
                )
            return

        # Normal chat/broadcast -> poore room ko bhejo
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "room_event",
                "sender_channel": self.channel_name,
                "payload": data,
            },
        )

    async def room_event(self, event):
        if not getattr(self, "is_connected", False):
            return

        payload = event["payload"]

        if (
            event["sender_channel"] == self.channel_name
            and payload.get("type") != "chat"
        ):
            return

        try:
            await self.send(text_data=json.dumps(payload))
        except Disconnected:
            pass

    async def direct_signal(self, event):
        if not getattr(self, "is_connected", False):
            return

        try:
            await self.send(text_data=json.dumps(event["payload"]))
        except Disconnected:
            pass

    @database_sync_to_async
    def get_active_meeting_info(self, room_id):
        meeting = Meeting.objects.filter(room_id=room_id, is_active=True).first()
        return (meeting.id, meeting.host_id) if meeting else None

    @database_sync_to_async
    def get_chat_history(self, meeting_id, limit=100):
        qs = (
            ChatMessage.objects.filter(meeting_id=meeting_id)
            .select_related("sender")
            .order_by("-created_at")[:limit]
        )
        messages = list(qs)
        messages.reverse()
        return [
            {
                "id": m.id,
                "sender_id": m.sender_id,
                "sender_email": m.sender.email,
                "sender_name": m.sender.first_name or m.sender.email,
                "message": m.message,
                "created_at": m.created_at.isoformat(),
            }
            for m in messages
        ]

    @database_sync_to_async
    def save_chat_message(self, meeting_id, user, message):
        msg = ChatMessage.objects.create(
            meeting_id=meeting_id,
            sender=user,
            message=message,
        )
        return {
            "id": msg.id,
            "created_at": msg.created_at.isoformat(),
        }