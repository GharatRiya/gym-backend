from django.db import models
from core.models import SoftDeleteModel, TimeStampedModel, AuditableMixin


class Subscription(SoftDeleteModel, TimeStampedModel, AuditableMixin):
    """Subscription plan model for gym membership packages."""
    
    # Basic Information
    name = models.CharField(max_length=150, help_text="Name of the subscription plan")
    price = models.DecimalField(
        max_digits=10, 
        decimal_places=2,
        help_text="Price of the subscription plan"
    )
    duration_days = models.PositiveIntegerField(
        help_text="Duration of the subscription in days"
    )
    description = models.TextField(
        blank=True,
        help_text="Detailed description of the subscription plan"
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Whether this plan is currently available for purchase"
    )
    
    class Meta:
        db_table = "subscription"
        ordering = ["price", "duration_days"]
        indexes = [
            models.Index(fields=["is_active", "price"]),
            models.Index(fields=["-created_at"]),
        ]
    
    def __str__(self):
        return f"{self.name} - ${self.price} ({self.duration_days} days)"
    
    @property
    def active_features_count(self):
        """Count of active features in this subscription."""
        return self.features.filter(is_available=True).count()
    
    @property
    def monthly_price(self):
        """Calculate approximate monthly price."""
        if self.duration_days == 0:
            return 0
        return (self.price * 30) / self.duration_days


class SubscriptionFeature(models.Model):
    """Features included in a subscription plan."""
    
    subscription = models.ForeignKey(
        Subscription,
        on_delete=models.CASCADE,
        related_name="features",
        help_text="Subscription plan this feature belongs to"
    )
    name = models.CharField(
        max_length=150,
        help_text="Name of the feature"
    )
    description = models.TextField(
        blank=True,
        help_text="Detailed description of the feature"
    )
    is_available = models.BooleanField(
        default=True,
        help_text="Whether this feature is available in the plan"
    )
    
    class Meta:
        db_table = "subscription_feature"
        ordering = ["subscription", "name"]
        indexes = [
            models.Index(fields=["subscription", "is_available"]),
        ]
    
    def __str__(self):
        return f"{self.subscription.name} - {self.name}"


class UserSubscription(SoftDeleteModel, TimeStampedModel, AuditableMixin):
    """Track user subscriptions and their status."""
    
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        EXPIRED = "expired", "Expired"
        CANCELLED = "cancelled", "Cancelled"
        PENDING = "pending", "Pending"
    
    user = models.ForeignKey(
        "users.User",
        on_delete=models.CASCADE,
        related_name="user_subscriptions",
        help_text="User who subscribed"
    )
    subscription = models.ForeignKey(
        Subscription,
        on_delete=models.PROTECT,
        related_name="user_subscriptions",
        help_text="Subscription plan"
    )
    start_date = models.DateField(help_text="Subscription start date")
    end_date = models.DateField(help_text="Subscription end date")
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True
    )
    price_paid = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        help_text="Actual price paid for this subscription"
    )
    notes = models.TextField(
        blank=True,
        help_text="Additional notes about this subscription"
    )
    
    class Meta:
        db_table = "user_subscription"
        ordering = ["-start_date"]
        indexes = [
            models.Index(fields=["user", "status"]),
            models.Index(fields=["status", "-start_date"]),
            models.Index(fields=["end_date"]),
        ]
    
    def __str__(self):
        return f"{self.user.email} - {self.subscription.name} ({self.status})"
    
    @property
    def is_expired(self):
        """Check if subscription has expired."""
        from django.utils import timezone
        return timezone.now().date() > self.end_date
    
    @property
    def days_remaining(self):
        """Calculate days remaining in subscription."""
        from django.utils import timezone
        today = timezone.now().date()
        if today > self.end_date:
            return 0
        return (self.end_date - today).days
