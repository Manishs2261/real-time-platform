 
from django.urls import path


from .views import (
    CreateMeetingView,
    MeetingListView,
    MeetingDetailView,
    EndMeetingView,
    LiveKitTokenView,
    MeetingChatHistoryView,
)

urlpatterns = [

    path("create/", CreateMeetingView.as_view(), name="create-meeting"),
    path("list/",MeetingListView.as_view(),name = "meeting-list"),
    path("<str:room_id>/",MeetingDetailView.as_view(),name = "meeting-details"),
    path("<str:room_id>/end/",EndMeetingView.as_view(), name= "end-meeting" ),
    path("<str:room_id>/livekit-token/", LiveKitTokenView.as_view(), name="livekit-token"),
    path("<str:room_id>/chat/", MeetingChatHistoryView.as_view(), name="meeting-chat-history"),
    
]