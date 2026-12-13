

from rest_framework import generics
from .serializers import  RegisterSerializer
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated


class RegisterView(generics.CreateAPIView):
     serializer_class = RegisterSerializer


class ProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self,request):
        return Response({
            "message":"You are authenticated.",
            "email":request.user.email,
            "first_name":request.user.first_name,
        })