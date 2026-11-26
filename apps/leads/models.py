from django.db import models
from core.models import SoftDeleteModel, TimeStampedModel, AuditableMixin


class Lead(SoftDeleteModel, TimeStampedModel, AuditableMixin):
    """Lead model for gym membership inquiries."""
    
    class Gender(models.TextChoices):
        MALE = "male", "Male"
        FEMALE = "female", "Female"
        OTHER = "other", "Other"
    
    class Status(models.TextChoices):
        NEW = "new", "New"
        CONTACTED = "contacted", "Contacted"
        QUALIFIED = "qualified", "Qualified"
        CONVERTED = "converted", "Converted"
        LOST = "lost", "Lost"
    
    class PreferredTime(models.TextChoices):
        MORNING = "morning", "Morning (6AM - 12PM)"
        AFTERNOON = "afternoon", "Afternoon (12PM - 6PM)"
        EVENING = "evening", "Evening (6PM - 10PM)"
    
    class LeadSource(models.TextChoices):
        WEBSITE = "website", "Website"
        WALK_IN = "walk_in", "Walk-in"
        REFERRAL = "referral", "Referral"
        SOCIAL_MEDIA = "social_media", "Social Media"
        PHONE = "phone", "Phone Call"
        EMAIL = "email", "Email"
        OTHER = "other", "Other"
    
    # Basic Information
    name = models.CharField(max_length=150)
    phone = models.CharField(max_length=20, db_index=True)
    email = models.EmailField(max_length=191, null=True, blank=True)
    gender = models.CharField(max_length=10, choices=Gender.choices, null=True, blank=True)
    age = models.PositiveIntegerField(null=True, blank=True)
    
    # Lead Details
    goal = models.TextField(blank=True, help_text="Fitness goals and objectives")
    preferred_time = models.CharField(
        max_length=20, 
        choices=PreferredTime.choices, 
        null=True, 
        blank=True
    )
    plan_interested = models.CharField(
        max_length=150, 
        null=True, 
        blank=True,
        help_text="Membership plan the lead is interested in"
    )
    
    # Lead Tracking
    lead_source = models.CharField(
        max_length=20, 
        choices=LeadSource.choices, 
        default=LeadSource.WEBSITE
    )
    status = models.CharField(
        max_length=20, 
        choices=Status.choices, 
        default=Status.NEW,
        db_index=True
    )
    
    # Additional Information
    notes = models.TextField(blank=True, help_text="Additional notes about the lead")
    assigned_to = models.ForeignKey(
        "users.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_leads",
        help_text="Staff member assigned to follow up"
    )
    follow_up_date = models.DateField(null=True, blank=True)
    last_contacted_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = "lead"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "-created_at"]),
            models.Index(fields=["phone"]),
        ]
    
    def __str__(self):
        return f"{self.name} - {self.phone} ({self.status})"


class Offer(SoftDeleteModel, TimeStampedModel, AuditableMixin):
    """Special offers and promotions for leads."""
    
    class OfferType(models.TextChoices):
        DISCOUNT = "discount", "Discount"
        FREE_TRIAL = "free_trial", "Free Trial"
        BONUS = "bonus", "Bonus"
        PACKAGE = "package", "Package Deal"
    
    title = models.CharField(max_length=200)
    description = models.TextField()
    offer_type = models.CharField(max_length=20, choices=OfferType.choices)
    
    # Discount details
    discount_percentage = models.DecimalField(
        max_digits=5, 
        decimal_places=2, 
        null=True, 
        blank=True,
        help_text="Discount percentage (e.g., 20.00 for 20%)"
    )
    discount_amount = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        null=True, 
        blank=True,
        help_text="Fixed discount amount"
    )
    
    # Validity
    valid_from = models.DateField()
    valid_until = models.DateField()
    is_active = models.BooleanField(default=True)
    
    # Terms
    terms_and_conditions = models.TextField(blank=True)
    max_uses = models.PositiveIntegerField(
        null=True, 
        blank=True,
        help_text="Maximum number of times this offer can be used"
    )
    current_uses = models.PositiveIntegerField(default=0)
    
    # Associated leads
    leads = models.ManyToManyField(
        Lead, 
        blank=True, 
        related_name="offers",
        help_text="Leads who received this offer"
    )
    
    class Meta:
        db_table = "offer"
        ordering = ["-created_at"]
    
    def __str__(self):
        return f"{self.title} ({self.offer_type})"
    
    @property
    def is_valid(self):
        """Check if offer is currently valid."""
        from django.utils import timezone
        today = timezone.now().date()
        return (
            self.is_active and 
            self.valid_from <= today <= self.valid_until and
            (self.max_uses is None or self.current_uses < self.max_uses)
        )
