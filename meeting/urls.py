from django.urls import path


from .views import CreateMeetingView,MeetingListView

urlpatterns = [

    path("create/", CreateMeetingView.as_view(), name="create-meeting"),
    path("list/",MeetingListView.as_view(),name = "meeting-list"),
]