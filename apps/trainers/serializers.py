from rest_framework import serializers
from .models import Trainer


class TrainerSerializer(serializers.ModelSerializer):
    """Serializer for Trainer model"""
    
    full_name = serializers.ReadOnlyField()
    active_appointments_count = serializers.ReadOnlyField()
    
    class Meta:
        model = Trainer
        fields = [
            'id',
            'first_name',
            'last_name',
            'full_name',
            'email',
            'phone',
            'specialization',
            'bio',
            'certifications',
            'hourly_rate',
            'is_active',
            'available_slots',
            'services',
            'brand',
            'active_appointments_count',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def validate_email(self, value):
        """Validate email uniqueness"""
        instance = self.instance
        if instance and Trainer.objects.filter(email=value).exclude(id=instance.id).exists():
            raise serializers.ValidationError("A trainer with this email already exists.")
        elif not instance and Trainer.objects.filter(email=value).exists():
            raise serializers.ValidationError("A trainer with this email already exists.")
        return value
    
    def validate_hourly_rate(self, value):
        """Validate hourly rate is non-negative"""
        if value < 0:
            raise serializers.ValidationError("Hourly rate cannot be negative.")
        return value


class TrainerListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for listing trainers"""
    
    full_name = serializers.ReadOnlyField()
    
    class Meta:
        model = Trainer
        fields = [
            'id',
            'first_name',
            'last_name',
            'full_name',
            'email',
            'phone',
            'specialization',
            'hourly_rate',
            'is_active',
            'available_slots',
            'services',
            'brand',
        ]
