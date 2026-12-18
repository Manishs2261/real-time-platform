from rest_framework import serializers
from .models import Meeting

class MeetingSerializer(serializers.ModelSerializer):

    class Meta:
        model = Meeting
        fields = [
            "id",
            "title",
            "room_id",
            "host",
            "created_at",
            "is_active",
        ]

        read_only_fields = [
            "id",
            "room_id",
            "host",
            "created_at",
        ]