from django.db import models
from django.conf import settings

# Create your models here.


class Meeting(models.Model):

    title = models.CharField(max_length=225)

    room_id = models.CharField(max_length=100,unique=True)
    host = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="hosted_meetings",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)


    def __str__(self):
        return self.title