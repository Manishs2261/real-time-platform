
from yaml import serializer
from rest_framework.views import APIView

from django.shortcuts import get_object_or_404

# Create your views here.

from rest_framework.response import Response
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from .models import Meeting
from .serializers import MeetingSerializer
from  rest_framework.generics import ListAPIView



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

     def post(self,request,room_id ):
        meeting = get_object_or_404(Meeting,room_id= room_id)
        if meeting.host != request.user:
            return Response(
                {"details": "Only the host can end this meeting."},
                status = status.HTTP_403_FORBIDDEN,
            )
        meeting.is_active = False
        meeting.save()
        return Response({"details" : "Meeting ended."}, status = status.HTTP_200_OK)    
