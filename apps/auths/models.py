from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin, BaseUserManager
from django.db import models
from django.contrib.auth import get_user_model
from django.utils.translation import gettext_lazy as _
from core.models import TimeStampedModel, AuditableMixin, SoftDeleteModel
from django.utils import timezone


User = get_user_model()

class LoginHistory(TimeStampedModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="login_history")
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(null=True, blank=True)
    logged_out_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "login_history"


class PasswordResetOTP(TimeStampedModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="password_reset_otps")
    code = models.CharField(max_length=6)
    expires_at = models.DateTimeField()
    is_used = models.BooleanField(default=False)

    class Meta:
        db_table = "password_reset_otp"
        indexes = [
            models.Index(fields=["user", "code", "is_used", "expires_at"]),
        ]

    @classmethod
    def create_otp(cls, user, ttl_minutes: int = 10):
        # Simple 6-digit numeric OTP
        from random import randint

        code = f"{randint(0, 999999):06d}"
        expires_at = timezone.now() + timezone.timedelta(minutes=ttl_minutes)
        return cls.objects.create(user=user, code=code, expires_at=expires_at)