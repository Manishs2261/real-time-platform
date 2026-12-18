from django.contrib import admin
from .models import Meeting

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