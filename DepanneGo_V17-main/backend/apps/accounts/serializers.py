from django.contrib.auth.models import update_last_login
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework import serializers
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from apps.depanneurs.models import DepanneurProfile
from apps.drivers.models import DriverProfile
from apps.mechanics.models import MechanicProfile

from .models import User


class UserPublicSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = (
            "id",
            "email",
            "full_name",
            "phone",
            "role",
            "avatar",
            "is_active",
            "date_joined",
            "updated_at",
        )
        read_only_fields = fields


class RegisterSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    password_confirm = serializers.CharField(write_only=True, trim_whitespace=False)
    full_name = serializers.CharField(max_length=255)
    phone = serializers.CharField(max_length=30)
    role = serializers.ChoiceField(choices=User.Role.choices)

    def validate_email(self, value):
        email = User.objects.normalize_email(value).strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return email

    def validate_full_name(self, value):
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError("Full name is required.")
        return cleaned

    def validate_phone(self, value):
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError("Phone number is required.")
        return cleaned

    def validate_role(self, value):
        if value not in User.PUBLIC_REGISTRATION_ROLES:
            raise serializers.ValidationError(
                "Invalid role for public registration. Allowed roles: DRIVER, DEPANNEUR, MECHANIC."
            )
        return value

    def validate(self, attrs):
        password = attrs.get("password")
        password_confirm = attrs.get("password_confirm")

        if password != password_confirm:
            raise serializers.ValidationError(
                {"password_confirm": "Passwords do not match."}
            )

        candidate_user = User(
            email=attrs.get("email", ""),
            full_name=attrs.get("full_name", ""),
            phone=attrs.get("phone", ""),
            role=attrs.get("role", User.Role.DRIVER),
        )
        try:
            validate_password(password, user=candidate_user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"password": list(exc.messages)})

        return attrs

    def create(self, validated_data):
        validated_data.pop("password_confirm")
        password = validated_data.pop("password")
        profile_models = {
            User.Role.DRIVER: DriverProfile,
            User.Role.DEPANNEUR: DepanneurProfile,
            User.Role.MECHANIC: MechanicProfile,
        }
        with transaction.atomic():
            user = User.objects.create_user(password=password, **validated_data)
            profile_model = profile_models.get(user.role)
            if profile_model is not None:
                profile_model.objects.get_or_create(user=user)
        return user


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, attrs):
        email = User.objects.normalize_email(attrs["email"]).strip().lower()
        password = attrs["password"]

        user = User.objects.filter(email__iexact=email).first()
        if user is None or not user.check_password(password):
            raise AuthenticationFailed("Invalid email or password.")

        if not user.is_active:
            raise AuthenticationFailed("This account is inactive.")

        update_last_login(None, user)
        refresh = RefreshToken.for_user(user)

        return {
            "access": str(refresh.access_token),
            "refresh": str(refresh),
            "user": UserPublicSerializer(user, context=self.context).data,
        }


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField()

    def validate_refresh(self, value):
        token_str = value.strip()
        if not token_str:
            raise serializers.ValidationError("Refresh token is required.")
        try:
            self.token = RefreshToken(token_str)
        except TokenError:
            raise serializers.ValidationError("Invalid or expired refresh token.")
        return token_str

    def save(self, **kwargs):
        try:
            self.token.blacklist()
        except TokenError:
            raise serializers.ValidationError(
                {"refresh": "Invalid or expired refresh token."}
            )


class UserProfileUpdateSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(max_length=255, required=False, allow_blank=False)
    phone = serializers.CharField(max_length=30, required=False, allow_blank=True)

    class Meta:
        model = User
        fields = ("full_name", "phone", "avatar")

    def validate_full_name(self, value):
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError("Full name cannot be blank.")
        return cleaned

    def validate_phone(self, value):
        return value.strip()
