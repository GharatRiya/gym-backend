from django.contrib.auth import get_user_model
from rest_framework import serializers
from rest_framework_simplejwt.tokens import RefreshToken, TokenError

from .models import PasswordResetOTP


User = get_user_model()


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(max_length=191, write_only=True)

    def validate(self, data):
        from django.contrib.auth import authenticate
        user = authenticate(email=data["email"], password=data["password"])
        if not user:
            raise serializers.ValidationError("Invalid email or password")
        if not user.is_active:
            raise serializers.ValidationError("User account is inactive")
        refresh = RefreshToken.for_user(user)
        access_token = refresh.access_token
        return {
            "user": {"id": str(user.id), "email": user.email, "name": user.name, "user_type": user.user_type},
            "refresh": str(refresh),
            "refresh_expires": refresh.payload.get('exp') * 1000,  # Convert to milliseconds
            "access": str(access_token),
            "access_expires": access_token.payload.get('exp') * 1000,  # Convert to milliseconds
        }


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8, max_length=191)
    confirm_password = serializers.CharField(write_only=True, min_length=8, max_length=191)
    # API field agreeToTerms -> model field agree_to_terms
    agreeToTerms = serializers.BooleanField(source="agree_to_terms")

    class Meta:
        model = User
        fields = ("id", "name", "email", "age", "agreeToTerms", "password", "confirm_password")
        read_only_fields = ("id",)

    def validate(self, attrs):
        password = attrs.get("password")
        confirm_password = attrs.get("confirm_password")

        if password != confirm_password:
            raise serializers.ValidationError({"confirm_password": "Passwords do not match."})

        email = attrs.get("email")
        if User.objects.filter(email=email).exists():
            raise serializers.ValidationError({"email": "A user with this email already exists."})

        return attrs

    def create(self, validated_data):
        validated_data.pop("confirm_password", None)
        password = validated_data.pop("password")

        user = User.objects.create_user(
            password=password,
            user_type="member",
            **validated_data,
        )

        return user


class ForgotPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField()

    def validate(self, attrs):
        email = attrs.get("email")
        try:
            user = User.objects.get(email=email)
            attrs["user"] = user
        except User.DoesNotExist:
            # For security, don't reveal if the email exists; just pretend success
            attrs["user"] = None
        return attrs


class ResetPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField()
    otp = serializers.CharField(max_length=6)
    password = serializers.CharField(write_only=True, min_length=8, max_length=191)
    confirm_password = serializers.CharField(write_only=True, min_length=8, max_length=191)

    def validate(self, attrs):
        from django.utils import timezone

        email = attrs.get("email")
        otp = attrs.get("otp")
        password = attrs.get("password")
        confirm_password = attrs.get("confirm_password")

        if password != confirm_password:
            raise serializers.ValidationError({"confirm_password": "Passwords do not match."})

        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            raise serializers.ValidationError({"otp": "Invalid OTP or email."})

        now = timezone.now()
        otp_obj = (
            PasswordResetOTP.objects
            .filter(user=user, code=otp, is_used=False, expires_at__gte=now)
            .order_by("-created_at")
            .first()
        )

        if not otp_obj:
            raise serializers.ValidationError({"otp": "Invalid or expired OTP."})

        attrs["user"] = user
        attrs["otp_obj"] = otp_obj
        return attrs

    def save(self, **kwargs):
        user = self.validated_data["user"]
        otp_obj: PasswordResetOTP = self.validated_data["otp_obj"]
        password = self.validated_data["password"]

        user.set_password(password)
        user.save(update_fields=["password"])

        otp_obj.is_used = True
        otp_obj.save(update_fields=["is_used"])

        return user

class RefreshSerializer(serializers.Serializer):
    refresh = serializers.CharField()

    def validate(self, data):
        try:
            refresh = RefreshToken(data["refresh"])
        except TokenError:
            raise serializers.ValidationError("Invalid or expired refresh token")

        access_token = refresh.access_token

        # Get user from token
        user_id = refresh.payload.get("user_id")
        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            raise serializers.ValidationError("User not found")

        return {
            "user": {
                "id": str(user.id),
                "email": user.email,
                "name": getattr(user, "name", ""),
                "user_type": getattr(user, "user_type", ""),
            },
            "refresh": str(refresh),
            "refresh_expires": refresh.payload.get("exp") * 1000,  # Convert to milliseconds
            "access": str(access_token),
            "access_expires": access_token.payload.get("exp") * 1000,  # Convert to milliseconds
        }
    
class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField()
