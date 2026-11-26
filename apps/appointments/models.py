from django.db import models
from django.utils import timezone
from datetime import datetime, time as _time
from core.models import SoftDeleteModel, TimeStampedModel, AuditableMixin

class Appointment(SoftDeleteModel, TimeStampedModel, AuditableMixin):
    """Customer appointments/bookings"""
    
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        CONFIRMED = "confirmed", "Confirmed"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"
    
    name  = models.CharField(
        null=True,
        max_length=255,
        help_text="Name of the person for the appointment"
    )

    phone_number = models.CharField(
        null=True,
        max_length=20,
        help_text="Contact phone number"
    )
    service = models.CharField(
        max_length=255,
        blank=True,
        help_text="Additional notes for the appointment"
    )

    trainer = models.ForeignKey(
        "trainers.Trainer",
        on_delete=models.SET_NULL,
        related_name="trainer_appointments",
        null=True,
        blank=True,
        help_text="Trainer assigned to this appointment"
    )
    appointment_date = models.DateField(
        help_text="Date of the appointment"
    )
    slot = models.CharField(
        max_length=255,
        blank=True,
        help_text="Additional notes for the appointment"
    )
    start_time = models.TimeField(
        null=True,
        blank=True,
        help_text="Start time for the appointment"
    )
    end_time = models.TimeField(
        null=True,
        blank=True,
        help_text="End time for the appointment"
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        help_text="Status of the appointment"
    )
    notes = models.TextField(
        blank=True,
        help_text="Additional notes for the appointment"
    )
    cancellation_reason = models.TextField(
        blank=True,
        help_text="Reason for cancellation (if applicable)"
    )
    cancelled_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When the appointment was cancelled"
    )
    
    class Meta:
        db_table = "appointment"
        ordering = ["-appointment_date", "-start_time"]
        indexes = [
            models.Index(fields=["trainer", "appointment_date"]),
            models.Index(fields=["status", "appointment_date"]),
            models.Index(fields=["-created_at"]),
        ]
    
    
    def clean(self):
        from django.core.exceptions import ValidationError
        if self.start_time is not None and self.end_time is not None:
            if self.start_time >= self.end_time:
                raise ValidationError("Start time must be before end time")
        
        # Check if appointment is in the past
        if self.appointment_date < timezone.now().date():
            raise ValidationError("Cannot create appointment in the past")
    
    @property
    def is_upcoming(self):
        """Check if appointment is in the future"""
        now = timezone.now()
        # If start_time is not provided, treat the appointment as the end of the day
        start = self.start_time if self.start_time is not None else _time.max
        appointment_datetime = datetime.combine(self.appointment_date, start)
        return appointment_datetime > now.replace(tzinfo=None)
    
    @property
    def is_past(self):
        """Check if appointment is in the past"""
        return not self.is_upcoming
    
    def cancel(self, reason=""):
        """Cancel the appointment"""
        self.status = self.Status.CANCELLED
        self.cancellation_reason = reason
        self.cancelled_at = timezone.now()
        self.save()
    
    def confirm(self):
        """Confirm the appointment"""
        self.status = self.Status.CONFIRMED
        self.save()
    
    def complete(self):
        """Mark appointment as completed"""
        self.status = self.Status.COMPLETED
        self.save()

    @property
    def user(self):
        """Compatibility property for admin/listing that expects `user` field"""
        return getattr(self, 'created_by', None)
