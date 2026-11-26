from rest_framework import serializers
from .models import Lead, Offer
from apps.users.serializers import UserSerializer


class LeadSerializer(serializers.ModelSerializer):
    """Serializer for Lead model."""
    
    assigned_to_detail = UserSerializer(source="assigned_to", read_only=True)
    # offers_detail = serializers.SerializerMethodField()
    
    class Meta:
        model = Lead
        fields = (
            "id",
            "name",
            "phone",
            "email",
            "gender",
            "age",
            "goal",
            "preferred_time",
            "plan_interested",
            "lead_source",
            "status",
            "notes",
            "assigned_to",
            "assigned_to_detail",
            "follow_up_date",
            "last_contacted_at",
            "created_at",
            "updated_at",
            "created_by",
            "updated_by",
        )
        read_only_fields = ("created_by", "updated_by", "created_at", "updated_at")
    
    # def get_offers_detail(self, obj):
    #     """Get active offers for this lead."""
    #     active_offers = obj.offers.filter(is_active=True)
    #     return OfferSerializer(active_offers, many=True).data


class LeadCreateUpdateSerializer(serializers.ModelSerializer):
    """Serializer for creating and updating leads."""
    
    class Meta:
        model = Lead
        fields = (
            "name",
            "phone",
            "email",
            "gender",
            "age",
            "goal",
            "preferred_time",
            "plan_interested",
            "lead_source",
            "status",
            "notes",
            "assigned_to",
            "follow_up_date",
            "last_contacted_at",
        )
    
    def validate_phone(self, value):
        """Validate phone number format."""
        import re
        # Basic validation - adjust pattern as needed
        if not value:
            raise serializers.ValidationError("Phone number is required.")
        if not re.match(r'^\+?[\d\s\-\(\)]+$', value):
            raise serializers.ValidationError("Invalid phone number format.")
        return value
    
    def validate_age(self, value):
        """Validate age range."""
        if value is not None and (value < 10 or value > 100):
            raise serializers.ValidationError("Age must be between 10 and 100.")
        return value
    
    def validate_email(self, value):
        """Validate email format if provided."""
        if value:
            # Check if email already exists (optional)
            existing_lead = Lead.objects.filter(email=value).first()
            if existing_lead and self.instance and existing_lead.id != self.instance.id:
                # Only warn if updating a different lead
                pass
        return value
    
    def validate(self, attrs):
        """Cross-field validation."""
        # Ensure follow_up_date is in the future if provided
        if attrs.get('follow_up_date'):
            from django.utils import timezone
            if attrs['follow_up_date'] < timezone.now().date():
                raise serializers.ValidationError({
                    'follow_up_date': 'Follow-up date must be in the future.'
                })
        
        return attrs


class OfferSerializer(serializers.ModelSerializer):
    """Serializer for Offer model."""
    
    is_valid = serializers.ReadOnlyField()
    leads_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Offer
        fields = (
            "id",
            "title",
            "description",
            "offer_type",
            "discount_percentage",
            "discount_amount",
            "valid_from",
            "valid_until",
            "is_active",
            "is_valid",
            "terms_and_conditions",
            "max_uses",
            "current_uses",
            "leads_count",
            "created_at",
            "updated_at",
            "created_by",
            "updated_by",
        )
        read_only_fields = ("created_by", "updated_by", "created_at", "updated_at", "current_uses")
    
    def get_leads_count(self, obj):
        """Get count of leads associated with this offer."""
        return obj.leads.count()


class OfferCreateUpdateSerializer(serializers.ModelSerializer):
    """Serializer for creating and updating offers."""
    
    class Meta:
        model = Offer
        fields = (
            "title",
            "description",
            "offer_type",
            "discount_percentage",
            "discount_amount",
            "valid_from",
            "valid_until",
            "is_active",
            "terms_and_conditions",
            "max_uses",
        )
    
    def validate(self, attrs):
        """Validate offer dates and discount values."""
        valid_from = attrs.get("valid_from")
        valid_until = attrs.get("valid_until")
        
        if valid_from and valid_until and valid_from > valid_until:
            raise serializers.ValidationError({
                "valid_until": "Valid until date must be after valid from date."
            })
        
        discount_percentage = attrs.get("discount_percentage")
        discount_amount = attrs.get("discount_amount")
        
        if discount_percentage and (discount_percentage < 0 or discount_percentage > 100):
            raise serializers.ValidationError({
                "discount_percentage": "Discount percentage must be between 0 and 100."
            })
        
        if discount_amount and discount_amount < 0:
            raise serializers.ValidationError({
                "discount_amount": "Discount amount cannot be negative."
            })
        
        return attrs


class LeadOfferAssignmentSerializer(serializers.Serializer):
    """Serializer for assigning offers to leads."""
    
    lead_ids = serializers.ListField(
        child=serializers.IntegerField(),
        help_text="List of lead IDs to assign the offer to"
    )
    offer_id = serializers.IntegerField(help_text="Offer ID to assign")
    
    def validate_offer_id(self, value):
        """Validate offer exists and is active."""
        try:
            offer = Offer.objects.get(id=value)
            if not offer.is_valid:
                raise serializers.ValidationError("This offer is not currently valid.")
        except Offer.DoesNotExist:
            raise serializers.ValidationError("Offer not found.")
        return value
    
    def validate_lead_ids(self, value):
        """Validate all lead IDs exist."""
        existing_leads = Lead.objects.filter(id__in=value).count()
        if existing_leads != len(value):
            raise serializers.ValidationError("Some lead IDs are invalid.")
        return value
