from django.shortcuts import render

# Create your views here.

from rest_framework import generics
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

    def get_queryset(self):
        return Meeting.objects.filter(
            host = self.request.user
        ).order_by("created_at")