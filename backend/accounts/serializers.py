"""
API layer: Accounts module (UC-01 to UC-03).

Serializers validate request data and shape response data.
"""
from rest_framework import serializers
from rest_framework_simplejwt.exceptions import InvalidToken
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer, TokenRefreshSerializer

from .models import User


class RegisterSerializer(serializers.Serializer):
    """Input of register. Any other field in the request, such as role, is ignored."""

    name = serializers.CharField(max_length=100)
    email = serializers.EmailField(max_length=254)
    password = serializers.CharField(write_only=True, trim_whitespace=False)


class RegisteredUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "name", "email", "role")


class UserDepartmentSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()


class CurrentUserSerializer(serializers.ModelSerializer):
    department = UserDepartmentSerializer(read_only=True)  # null unless the user is an officer

    class Meta:
        model = User
        fields = ("id", "name", "email", "role", "department")


class LoginSerializer(TokenObtainPairSerializer):
    """simplejwt login, with the email cleaned and the password left exactly as typed."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["password"].trim_whitespace = False

    def validate_email(self, value):
        return User.objects.normalize_email(value)


class RefreshSerializer(TokenRefreshSerializer):
    """simplejwt refresh. A token of a deleted account gives 401 (simplejwt 5.5.1 would crash)."""

    def validate(self, attrs):
        try:
            return super().validate(attrs)
        except User.DoesNotExist:
            raise InvalidToken()
