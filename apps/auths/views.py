from .serializers import (
    LoginSerializer,
    LogoutSerializer,
    RefreshSerializer,
    RegisterSerializer,
    ForgotPasswordSerializer,
    ResetPasswordSerializer,
)
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import get_user_model
from django.conf import settings
from django.core.mail import send_mail
from .models import LoginHistory, PasswordResetOTP
from django.utils import timezone
from rest_framework.permissions import AllowAny, IsAuthenticated
from apps.users.serializers import UserSerializer

User = get_user_model()

class LoginView(generics.GenericAPIView):
    serializer_class = LoginSerializer
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = User.objects.get(email=request.data["email"])
        LoginHistory.objects.create(user=user, ip_address=request.META.get("REMOTE_ADDR"), user_agent=request.META.get("HTTP_USER_AGENT"))
        return Response(serializer.validated_data, status=status.HTTP_200_OK)


class RegisterView(generics.GenericAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        refresh = RefreshToken.for_user(user)
        access_token = refresh.access_token

        # record initial login
        LoginHistory.objects.create(
            user=user,
            ip_address=request.META.get("REMOTE_ADDR"),
            user_agent=request.META.get("HTTP_USER_AGENT"),
        )

        data = {
            "user": {
                "id": str(user.id),
                "email": user.email,
                "name": user.name,
                "user_type": user.user_type,
            },
            "refresh": str(refresh),
            "refresh_expires": refresh.payload.get("exp"),
            "access": str(access_token),
            "access_expires": access_token.payload.get("exp"),
        }

        return Response(data, status=status.HTTP_201_CREATED)

class RefreshView(generics.GenericAPIView):
    serializer_class = RefreshSerializer
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(serializer.validated_data, status=status.HTTP_200_OK)
    
class LogoutView(generics.GenericAPIView):
    serializer_class = LogoutSerializer

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        token = RefreshToken(serializer.validated_data["refresh"])
        token.blacklist()
        # mark logout time
        LoginHistory.objects.filter(user=request.user, logged_out_at__isnull=True).update(logged_out_at=timezone.now())
        return Response({"message": "Successfully logged out"}, status=status.HTTP_200_OK)

class ForgotPasswordView(generics.GenericAPIView):
    serializer_class = ForgotPasswordSerializer
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data.get("email")
        user = serializer.validated_data.get("user")

        # Only generate/send OTP if user exists
        if user and email:
            otp_obj = PasswordResetOTP.create_otp(user)
            subject = "Your password reset code"
            message = (
                f"Your one-time password (OTP) for resetting your account is: {otp_obj.code}\n\n"
                f"This code will expire in 10 minutes. If you did not request this, you can ignore this email."
            )
            from_email = getattr(settings, "DEFAULT_FROM_EMAIL", "no-reply@example.com")
            try:
                send_mail(subject, message, from_email, [email], fail_silently=False)
            except Exception as e:
                print(f"Failed to send password reset email to {email}: {e}")
                # In case of email backend issues, we don't block the API
                pass

        # Always respond success so we don't leak whether the email exists
        return Response({"detail": "If an account with this email exists, an OTP has been sent."}, status=status.HTTP_200_OK)

class ResetPasswordView(generics.GenericAPIView):
    serializer_class = ResetPasswordSerializer
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({"message": "Password has been reset successfully."}, status=status.HTTP_200_OK)

class MeView(generics.RetrieveAPIView):
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user
