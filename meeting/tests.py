from django.test import TestCase

# Create your tests here.
from datetime import timedelta
from io import StringIO
from channels.testing import WebsocketCommunicator
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TransactionTestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken
from config.asgi import application
from .models import Meeting, ChatMessage

User = get_user_model()


class MeetingAPITests(APITestCase):

    def setUp(self):
        self.host = User.objects.create_user(
            email="host@example.com",
            password="Password123",
            first_name="Host",
        )
        self.guest = User.objects.create_user(
            email="guest@example.com",
            password="Password123",
            first_name="Guest",
        )

    def test_create_and_list_meeting(self):
        self.client.force_authenticate(user=self.host)
        res = self.client.post(
            "/api/meetings/create/",
            {"title": "Sprint Review"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertTrue(len(res.data["room_id"]) > 0)

        list_res = self.client.get("/api/meetings/list/")
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_res.data), 1)

    def test_only_host_can_end_meeting(self):
        meeting = Meeting.objects.create(title="Standup", host=self.host)

        # Guest cannot end host's meeting
        self.client.force_authenticate(user=self.guest)
        guest_res = self.client.post(f"/api/meetings/{meeting.room_id}/end/")
        self.assertEqual(guest_res.status_code, status.HTTP_403_FORBIDDEN)

        # Host can end the meeting
        self.client.force_authenticate(user=self.host)
        host_res = self.client.post(f"/api/meetings/{meeting.room_id}/end/")
        self.assertEqual(host_res.status_code, status.HTTP_200_OK)

        # Ended meeting is no longer joinable
        detail_res = self.client.get(f"/api/meetings/{meeting.room_id}/")
        self.assertEqual(detail_res.status_code, status.HTTP_404_NOT_FOUND)

    def test_chat_history_persists_after_meeting_ends(self):
        meeting = Meeting.objects.create(title="Notes", host=self.host, is_active=False)
        ChatMessage.objects.create(
            meeting=meeting, sender=self.host, message="Check https://example.com"
        )
        self.client.force_authenticate(user=self.host)
        res = self.client.get(f"/api/meetings/{meeting.room_id}/chat/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data), 1)
        self.assertEqual(res.data[0]["message"], "Check https://example.com")

    def test_cleanup_old_chats_command(self):
        ended = Meeting.objects.create(title="Old", host=self.host, is_active=False)
        old_msg = ChatMessage.objects.create(
            meeting=ended, sender=self.host, message="Old message"
        )
        # Backdate created_at beyond 30 days
        ChatMessage.objects.filter(id=old_msg.id).update(
            created_at=timezone.now() - timedelta(days=45)
        )
        recent_msg = ChatMessage.objects.create(
            meeting=ended, sender=self.host, message="Recent message"
        )

        active = Meeting.objects.create(title="Active", host=self.host, is_active=True)
        for i in range(5):
            ChatMessage.objects.create(
                meeting=active, sender=self.host, message=f"Msg {i}"
            )

        out = StringIO()
        call_command("cleanup_old_chats", days=30, keep_per_active=3, dry_run=True, stdout=out)
        self.assertTrue(ChatMessage.objects.filter(id=old_msg.id).exists())
        self.assertEqual(ChatMessage.objects.filter(meeting=active).count(), 5)

        call_command("cleanup_old_chats", days=30, keep_per_active=3, stdout=out)
        self.assertFalse(ChatMessage.objects.filter(id=old_msg.id).exists())
        self.assertTrue(ChatMessage.objects.filter(id=recent_msg.id).exists())
        self.assertEqual(ChatMessage.objects.filter(meeting=active).count(), 3)


class MeetingWebSocketTests(TransactionTestCase):

    async def test_unauthenticated_websocket_rejected(self):
        user = await User.objects.acreate_user(
            email="ws1@example.com", password="Password123"
        )
        meeting = await Meeting.objects.acreate(title="WS Room", host=user)

        communicator = WebsocketCommunicator(
            application, f"/ws/meeting/{meeting.room_id}/"
        )
        connected, _ = await communicator.connect()
        self.assertFalse(connected)

    async def test_authenticated_websocket_join_and_chat(self):
        host = await User.objects.acreate_user(
            email="wshost@example.com", password="Password123", first_name="Host"
        )
        guest = await User.objects.acreate_user(
            email="wsguest@example.com", password="Password123", first_name="Guest"
        )
        meeting = await Meeting.objects.acreate(title="Live Call", host=host)

        host_token = str(AccessToken.for_user(host))
        guest_token = str(AccessToken.for_user(guest))

        c1 = WebsocketCommunicator(
            application, f"/ws/meeting/{meeting.room_id}/?token={host_token}"
        )
        c2 = WebsocketCommunicator(
            application, f"/ws/meeting/{meeting.room_id}/?token={guest_token}"
        )

        ok1, _ = await c1.connect()
        self.assertTrue(ok1)
        joined1 = await c1.receive_json_from()
        self.assertEqual(joined1["type"], "room_joined")
        self.assertTrue(joined1["is_host"])

        ok2, _ = await c2.connect()
        self.assertTrue(ok2)
        joined2 = await c2.receive_json_from()
        self.assertEqual(joined2["type"], "room_joined")
        self.assertFalse(joined2["is_host"])
        self.assertEqual(len(joined2["participants"]), 1)

        notice = await c1.receive_json_from()
        self.assertEqual(notice["type"], "user_joined")

        # Send chat from c2 -> both c1 and c2 receive it
        await c2.send_json_to({"type": "chat", "message": "Namaste!"})
        msg1 = await c1.receive_json_from()
        msg2 = await c2.receive_json_from()
        self.assertEqual(msg1["message"], "Namaste!")
        self.assertEqual(msg2["sender_name"], "Guest")

        # A third late joiner should receive saved chat_history in room_joined
        late_user = await User.objects.acreate_user(
            email="wslate@example.com", password="Password123", first_name="Late"
        )
        late_token = str(AccessToken.for_user(late_user))
        c3 = WebsocketCommunicator(
            application, f"/ws/meeting/{meeting.room_id}/?token={late_token}"
        )
        ok3, _ = await c3.connect()
        self.assertTrue(ok3)
        joined3 = await c3.receive_json_from()
        self.assertEqual(len(joined3["chat_history"]), 1)
        self.assertEqual(joined3["chat_history"][0]["message"], "Namaste!")

        await c1.disconnect()
        await c2.disconnect()
        await c3.disconnect()