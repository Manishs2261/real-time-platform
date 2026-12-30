
from rest_framework.views import APIView
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer

from django.shortcuts import get_object_or_404

# Create your views here.

from rest_framework.response import Response
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from .models import Meeting, ChatMessage
from .serializers import MeetingSerializer, ChatMessageSerializer
from rest_framework.generics import ListAPIView

import uuid
from django.conf import settings
from livekit import api as livekit_api



class CreateMeetingView(generics.CreateAPIView):

    serializer_class = MeetingSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save(host = self.request.user)

class MeetingListView(ListAPIView):
    serializer_class = MeetingSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = "room_id"

    
    def get_queryset(self):
        return Meeting.objects.filter(
            host = self.request.user
        ).order_by("created_at")

  


class MeetingDetailView(generics.RetrieveAPIView):
    serializer_class = MeetingSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = "room_id"

    def get_queryset(self):
        return Meeting.objects.filter(
            is_active = True
        )


class EndMeetingView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, room_id):
        meeting = get_object_or_404(Meeting, room_id=room_id)
        if meeting.host != request.user:
            return Response(
                {"detail": "Only the host can end this meeting."},
                status=status.HTTP_403_FORBIDDEN,
            )
        meeting.is_active = False
        meeting.save()

        # Notify everyone currently inside the WebSocket room
        channel_layer = get_channel_layer()
        async_to_sync(channel_layer.group_send)(
            f"meeting_{room_id}",
            {
                "type": "room_event",
                "sender_channel": None,
                "payload": {
                    "type": "meeting_ended",
                    "message": "The host ended this meeting.",
                },
            },
        )

        return Response({"detail": "Meeting ended."}, status=status.HTTP_200_OK)    


class LiveKitTokenView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, room_id):
        meeting = get_object_or_404(Meeting, room_id=room_id, is_active=True)
        display_name = request.user.first_name or request.user.email
        participant_identity = f"{request.user.id}-{uuid.uuid4().hex[:6]}"

        token = (
            livekit_api.AccessToken(
                settings.LIVEKIT_API_KEY,
                settings.LIVEKIT_API_SECRET,
            )
            .with_identity(participant_identity)
            .with_name(display_name)
            .with_grants(
                livekit_api.VideoGrants(
                    room_join=True,
                    room=meeting.room_id,
                    can_publish=True,
                    can_subscribe=True,
                )
            )
        )

        return Response(
            {
                "token": token.to_jwt(),
                "url": settings.LIVEKIT_URL,
                "room_id": meeting.room_id,
                "is_host": meeting.host_id == request.user.id,
            },
            status=status.HTTP_200_OK,
        )


class MeetingChatHistoryView(ListAPIView):
    serializer_class = ChatMessageSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        room_id = self.kwargs["room_id"]
        meeting = get_object_or_404(Meeting, room_id=room_id)
        return ChatMessage.objects.filter(meeting=meeting).select_related("sender")