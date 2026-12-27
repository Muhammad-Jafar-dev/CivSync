"""
API layer: Accounts module (UC-01 to UC-03).

Views receive requests, check permissions, validate input with a serializer,
call one function in services.py and return JSON. No business rules here.
"""
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .serializers import (
    CurrentUserSerializer, LoginSerializer, RefreshSerializer, RegisteredUserSerializer, RegisterSerializer,
)
from .services import register_citizen
from .throttles import LoginRateThrottle


class RegisterView(APIView):
    """UC-01 Register Account."""

    authentication_classes = ()  # an old token in the request must not block registration
    permission_classes = (AllowAny,)

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = register_citizen(**serializer.validated_data)
        return Response(RegisteredUserSerializer(user).data, status=status.HTTP_201_CREATED)


class LoginView(TokenObtainPairView):
    """UC-02 Log In."""

    permission_classes = (AllowAny,)
    serializer_class = LoginSerializer
    throttle_classes = (LoginRateThrottle,)


class RefreshView(TokenRefreshView):
    permission_classes = (AllowAny,)
    serializer_class = RefreshSerializer


class CurrentUserView(APIView):
    permission_classes = (IsAuthenticated,)

    def get(self, request):
        return Response(CurrentUserSerializer(request.user).data)
