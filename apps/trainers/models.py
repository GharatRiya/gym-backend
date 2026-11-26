from django.db import models
from django.core.validators import MinValueValidator, EmailValidator
from core.models import SoftDeleteModel, TimeStampedModel, AuditableMixin


class Trainer(SoftDeleteModel, TimeStampedModel, AuditableMixin):
    """Trainers who provide services at the gym"""
    
    first_name = models.CharField(
        max_length=100,
        help_text="Trainer's first name"
    )
    last_name = models.CharField(
        max_length=100,
        help_text="Trainer's last name"
    )
    email = models.EmailField(
        max_length=191,
        unique=True,
        validators=[EmailValidator()],
        help_text="Trainer's email address"
    )
    phone = models.CharField(
        max_length=20,
        blank=True,
        help_text="Trainer's phone number"
    )
    specialization = models.CharField(
        max_length=200,
        blank=True,
        help_text="Trainer's area of specialization (e.g., Yoga, CrossFit, Personal Training)"
    )
    bio = models.TextField(
        blank=True,
        help_text="Trainer's biography and background"
    )
    certifications = models.TextField(
        blank=True,
        help_text="Trainer's certifications and qualifications"
    )
    hourly_rate = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        default=0,
        help_text="Hourly rate for trainer services"
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Whether this trainer is currently active"
    )
    available_slots = models.JSONField(
        default=list,
        blank=True,
        help_text="Array of available time slot IDs for trainer (e.g., [1, 2, 3])"
    )
    services = models.JSONField(
        default=list,
        blank=True,
        help_text="Array of static service IDs that the trainer provides (e.g., ['personal_training', 'group_class', 'nutrition_consultation'])"
    )
    
    # Brand relationship for multi-brand support
    brand = models.ForeignKey(
        "brand.Brand",
        on_delete=models.CASCADE,
        related_name="trainers",
        null=True,
        blank=True,
        help_text="Brand this trainer belongs to"
    )
    
    class Meta:
        db_table = "trainer"
        ordering = ["first_name", "last_name"]
        indexes = [
            models.Index(fields=["email"]),
            models.Index(fields=["is_active", "brand"]),
            models.Index(fields=["-created_at"]),
        ]
    
    def __str__(self):
        return f"{self.first_name} {self.last_name}"
    
    @property
    def full_name(self):
        """Returns trainer's full name"""
        return f"{self.first_name} {self.last_name}"
    
    @property
    def active_appointments_count(self):
        """Count of active appointments for this trainer"""
        return self.trainer_appointments.filter(
            status__in=['pending', 'confirmed']
        ).count()
