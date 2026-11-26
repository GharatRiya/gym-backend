from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta
from .models import Subscription, SubscriptionFeature, UserSubscription

User = get_user_model()


class SubscriptionModelTest(TestCase):
    """Test cases for Subscription model."""
    
    def setUp(self):
        """Set up test data."""
        self.subscription = Subscription.objects.create(
            name="Basic Plan",
            price=29.99,
            duration_days=30,
            description="Basic gym membership",
            is_active=True
        )
        
        self.feature1 = SubscriptionFeature.objects.create(
            subscription=self.subscription,
            name="Access to gym equipment",
            is_available=True
        )
        
        self.feature2 = SubscriptionFeature.objects.create(
            subscription=self.subscription,
            name="Free water",
            is_available=True
        )
    
    def test_subscription_creation(self):
        """Test subscription is created correctly."""
        self.assertEqual(self.subscription.name, "Basic Plan")
        self.assertEqual(float(self.subscription.price), 29.99)
        self.assertEqual(self.subscription.duration_days, 30)
        self.assertTrue(self.subscription.is_active)
    
    def test_subscription_str(self):
        """Test string representation."""
        expected = f"Basic Plan - $29.99 (30 days)"
        self.assertEqual(str(self.subscription), expected)
    
    def test_active_features_count(self):
        """Test active features count property."""
        self.assertEqual(self.subscription.active_features_count, 2)
        
        # Disable one feature
        self.feature2.is_available = False
        self.feature2.save()
        
        self.assertEqual(self.subscription.active_features_count, 1)
    
    def test_monthly_price(self):
        """Test monthly price calculation."""
        # For 30-day subscription
        self.assertEqual(self.subscription.monthly_price, 29.99)
        
        # For 90-day subscription
        self.subscription.duration_days = 90
        self.subscription.save()
        expected_monthly = (29.99 * 30) / 90
        self.assertAlmostEqual(float(self.subscription.monthly_price), expected_monthly, places=2)


class UserSubscriptionModelTest(TestCase):
    """Test cases for UserSubscription model."""
    
    def setUp(self):
        """Set up test data."""
        self.user = User.objects.create_user(
            email="test@example.com",
            password="testpass123"
        )
        
        self.subscription = Subscription.objects.create(
            name="Premium Plan",
            price=49.99,
            duration_days=30,
            is_active=True
        )
        
        self.today = timezone.now().date()
        self.end_date = self.today + timedelta(days=30)
        
        self.user_subscription = UserSubscription.objects.create(
            user=self.user,
            subscription=self.subscription,
            start_date=self.today,
            end_date=self.end_date,
            status=UserSubscription.Status.ACTIVE,
            price_paid=49.99
        )
    
    def test_user_subscription_creation(self):
        """Test user subscription is created correctly."""
        self.assertEqual(self.user_subscription.user, self.user)
        self.assertEqual(self.user_subscription.subscription, self.subscription)
        self.assertEqual(self.user_subscription.status, UserSubscription.Status.ACTIVE)
    
    def test_is_expired(self):
        """Test is_expired property."""
        # Active subscription
        self.assertFalse(self.user_subscription.is_expired)
        
        # Expired subscription
        self.user_subscription.end_date = self.today - timedelta(days=1)
        self.user_subscription.save()
        self.assertTrue(self.user_subscription.is_expired)
    
    def test_days_remaining(self):
        """Test days_remaining property."""
        expected_days = (self.end_date - self.today).days
        self.assertEqual(self.user_subscription.days_remaining, expected_days)
        
        # Expired subscription should return 0
        self.user_subscription.end_date = self.today - timedelta(days=1)
        self.user_subscription.save()
        self.assertEqual(self.user_subscription.days_remaining, 0)
