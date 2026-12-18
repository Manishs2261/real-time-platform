from django.db import models
from django.conf import settings
import uuid

# Create your models here.

def generate_room_id():
    return uuid.uuid4().hex[:10]


class Meeting(models.Model):

    title = models.CharField(max_length=225)

    room_id = models.CharField(max_length=100,
    unique=True,
    default=generate_room_id,
    
    )
    host = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="hosted_meetings",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)


    def __str__(self):
        return self.title