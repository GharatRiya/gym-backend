from rest_framework import serializers
from django.utils import timezone
from django.db import models as django_models
from .models import Appointment

# ===========================
# Appointment Serializers
# ===========================

class AppointmentSerializer(serializers.ModelSerializer):
    """Serializer for Appointment model with nested info"""
    created_by_name = serializers.CharField(source='created_by.full_name', read_only=True, allow_null=True)
    created_by_email = serializers.CharField(source='created_by.email', read_only=True, allow_null=True)
    trainer_name = serializers.CharField(source='trainer.full_name', read_only=True, allow_null=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    is_upcoming = serializers.BooleanField(read_only=True)
    is_past = serializers.BooleanField(read_only=True)
    
    class Meta:
        model = Appointment
        fields = (
            "id",
            "name",
            "phone_number",
            "service",
            "created_by",
            "created_by_name",
            "created_by_email",
            "trainer",
            "trainer_name",
            "appointment_date",
            "slot",
            "start_time",
            "end_time",
            "status",
            "status_display",
            "notes",
            "cancellation_reason",
            "cancelled_at",
            "is_upcoming",
            "is_past",
            "created_at",
            "updated_at",
            "created_by",
            "updated_by",
        )
        read_only_fields = (
            "created_by", "updated_by", "created_at", "updated_at",
            "cancelled_at", "reminder_sent"
        )

class AppointmentCreateUpdateSerializer(serializers.ModelSerializer):
    """Serializer for creating and updating Appointment"""
    
    class Meta:
        model = Appointment
        fields = (
            "name",
            "phone_number",
            "service",
            "trainer",
            "appointment_date",
            "start_time",
            "end_time",
            "slot",
            "notes",
        )
    
    def validate(self, data):
        appointment_date = data.get('appointment_date')
        slot = data.get('slot')
        trainer = data.get('trainer')

        # Validate date is not in the past
        if appointment_date and appointment_date < timezone.now().date():
            raise serializers.ValidationError({
                "appointment_date": "Cannot create appointment in the past"
            })

        # If slot is provided, ensure no conflicting appointment exists for the same
        # date/trainer/slot (excluding cancelled/no-show)
        if slot and appointment_date:
            queryset = Appointment.objects.filter(
                appointment_date=appointment_date,
                slot=slot,
                is_deleted=False
            ).exclude(
                status__in=[Appointment.Status.CANCELLED]
            )

            if trainer:
                queryset = queryset.filter(trainer=trainer)

            if self.instance:
                queryset = queryset.exclude(id=self.instance.id)

            if queryset.exists():
                raise serializers.ValidationError({
                    "slot": "This slot is already booked for the selected trainer/date"
                })

        return data


class AppointmentCancelSerializer(serializers.Serializer):
    """Serializer for cancelling an appointment"""
    
    cancellation_reason = serializers.CharField(required=False, allow_blank=True)

