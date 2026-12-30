from rest_framework import serializers
from .models import Meeting, ChatMessage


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


class ChatMessageSerializer(serializers.ModelSerializer):
    sender_id = serializers.IntegerField(source="sender.id", read_only=True)
    sender_email = serializers.EmailField(source="sender.email", read_only=True)
    sender_name = serializers.SerializerMethodField()

    class Meta:
        model = ChatMessage
        fields = [
            "id",
            "sender_id",
            "sender_email",
            "sender_name",
            "message",
            "created_at",
        ]

    def get_sender_name(self, obj):
        return obj.sender.first_name or obj.sender.email