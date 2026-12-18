 
from django.urls import path


from .views import CreateMeetingView,MeetingListView,MeetingDetailView,EndMeetingView

urlpatterns = [

    path("create/", CreateMeetingView.as_view(), name="create-meeting"),
    path("list/",MeetingListView.as_view(),name = "meeting-list"),
    path("<str:room_id>/",MeetingDetailView.as_view(),name = "meeting-details"),
    path("<str:room_id>/end/",EndMeetingView.as_view(), name= "end-meeting" ),
    
]