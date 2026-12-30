from django.contrib import admin
from .models import Meeting, ChatMessage

# Register your models here.

@admin.register(Meeting)
class MeetingAdmin(admin.ModelAdmin):

    list_display = (
        "title",
        "room_id",
        "host",
        "created_at",
        "is_active",
    )

    list_filter = ("is_active","created_at")
    search_fields = ("title","room_id","host__email")


@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
    list_display = ("meeting", "sender", "message", "created_at")
    list_filter = ("created_at",)
    search_fields = ("meeting__room_id", "sender__email", "message")