from rest_framework import serializers
from .models import Subscription, SubscriptionFeature, UserSubscription
from apps.users.serializers import UserSerializer


class SubscriptionFeatureSerializer(serializers.ModelSerializer):
    """Serializer for SubscriptionFeature model."""
    
    class Meta:
        model = SubscriptionFeature
        fields = (
            "id",
            "name",
            "description",
            "is_available",
        )


class SubscriptionSerializer(serializers.ModelSerializer):
    """Serializer for Subscription model with nested features."""
    
    features = SubscriptionFeatureSerializer(many=True, read_only=True)
    active_features_count = serializers.IntegerField(read_only=True)
    monthly_price = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        read_only=True
    )
    
    class Meta:
        model = Subscription
        fields = (
            "id",
            "name",
            "price",
            "duration_days",
            "description",
            "is_active",
            "features",
            "active_features_count",
            "monthly_price",
            "created_at",
            "updated_at",
            "created_by",
            "updated_by",
        )
        read_only_fields = ("created_by", "updated_by", "created_at", "updated_at")


class SubscriptionCreateUpdateSerializer(serializers.ModelSerializer):
    """Serializer for creating and updating subscriptions with features."""
    
    features = SubscriptionFeatureSerializer(many=True)
    
    class Meta:
        model = Subscription
        fields = (
            "name",
            "price",
            "duration_days",
            "description",
            "is_active",
            "features",
        )
    
    def validate_price(self, value):
        """Validate price is positive."""
        if value < 0:
            raise serializers.ValidationError("Price must be a positive value.")
        return value
    
    def validate_duration_days(self, value):
        """Validate duration is positive."""
        if value < 1:
            raise serializers.ValidationError("Duration must be at least 1 day.")
        return value
    
    def validate_name(self, value):
        """Validate name is unique."""
        if self.instance:
            # Update case - exclude current instance
            if Subscription.objects.filter(name=value).exclude(id=self.instance.id).exists():
                raise serializers.ValidationError("A subscription with this name already exists.")
        else:
            # Create case
            if Subscription.objects.filter(name=value).exists():
                raise serializers.ValidationError("A subscription with this name already exists.")
        return value
    
    def validate_features(self, value):
        """Validate features list."""
        if not value:
            raise serializers.ValidationError("At least one feature is required.")
        
        # Check for duplicate feature names
        feature_names = [f.get('name', '').strip().lower() for f in value if f.get('name')]
        if len(feature_names) != len(set(feature_names)):
            raise serializers.ValidationError("Duplicate feature names are not allowed.")
        
        return value
    
    def create(self, validated_data):
        """Create subscription with features."""
        features_data = validated_data.pop('features')
        subscription = Subscription.objects.create(**validated_data)
        
        # Create features
        for feature_data in features_data:
            # Remove id field if present (frontend sends id: null for new features)
            feature_data.pop('id', None)
            SubscriptionFeature.objects.create(
                subscription=subscription,
                **feature_data
            )
        
        return subscription
    
    def update(self, instance, validated_data):
        """Update subscription and manage features."""
        features_data = validated_data.pop('features', None)
        
        # Update subscription fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        
        # Update features if provided
        if features_data is not None:
            # Get existing feature IDs
            existing_feature_ids = []
            
            for feature_data in features_data:
                feature_id = feature_data.get('id')
                
                if feature_id:
                    # Update existing feature
                    try:
                        feature = SubscriptionFeature.objects.get(
                            id=feature_id,
                            subscription=instance
                        )
                        for attr, value in feature_data.items():
                            if attr != 'id':
                                setattr(feature, attr, value)
                        feature.save()
                        existing_feature_ids.append(feature_id)
                    except SubscriptionFeature.DoesNotExist:
                        # Create new feature if ID doesn't exist
                        feature = SubscriptionFeature.objects.create(
                            subscription=instance,
                            name=feature_data.get('name'),
                            description=feature_data.get('description', ''),
                            is_available=feature_data.get('is_available', True)
                        )
                        existing_feature_ids.append(feature.id)
                else:
                    # Create new feature (id is null or not provided)
                    # Remove id field before creating
                    feature_data.pop('id', None)
                    feature = SubscriptionFeature.objects.create(
                        subscription=instance,
                        **feature_data
                    )
                    existing_feature_ids.append(feature.id)
            
            # Delete features that are no longer in the list
            instance.features.exclude(id__in=existing_feature_ids).delete()
        
        return instance


class UserSubscriptionSerializer(serializers.ModelSerializer):
    """Serializer for UserSubscription model."""
    
    user_detail = UserSerializer(source="user", read_only=True)
    subscription_detail = SubscriptionSerializer(source="subscription", read_only=True)
    is_expired = serializers.BooleanField(read_only=True)
    days_remaining = serializers.IntegerField(read_only=True)
    
    class Meta:
        model = UserSubscription
        fields = (
            "id",
            "user",
            "user_detail",
            "subscription",
            "subscription_detail",
            "start_date",
            "end_date",
            "status",
            "price_paid",
            "notes",
            "is_expired",
            "days_remaining",
            "created_at",
            "updated_at",
            "created_by",
            "updated_by",
        )
        read_only_fields = ("created_by", "updated_by", "created_at", "updated_at")


class UserSubscriptionCreateUpdateSerializer(serializers.ModelSerializer):
    """Serializer for creating and updating user subscriptions."""
    
    class Meta:
        model = UserSubscription
        fields = (
            "user",
            "subscription",
            "start_date",
            "end_date",
            "status",
            "price_paid",
            "notes",
        )
    
    def validate(self, attrs):
        """Cross-field validation."""
        start_date = attrs.get('start_date')
        end_date = attrs.get('end_date')
        
        if start_date and end_date and start_date >= end_date:
            raise serializers.ValidationError({
                'end_date': 'End date must be after start date.'
            })
        
        return attrs
    
    def validate_price_paid(self, value):
        """Validate price_paid is positive."""
        if value < 0:
            raise serializers.ValidationError("Price paid must be a positive value.")
        return value
