from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from django.utils import timezone
from django.db.models import Count, Sum, Q
from .models import Subscription, SubscriptionFeature, UserSubscription
from .serializers import (
    SubscriptionSerializer,
    SubscriptionCreateUpdateSerializer,
    UserSubscriptionSerializer,
    UserSubscriptionCreateUpdateSerializer,
)


class SubscriptionViewSet(viewsets.ModelViewSet):
    """ViewSet for managing gym subscription plans."""
    
    queryset = Subscription.objects.prefetch_related('features').all()
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["is_active", "duration_days"]
    search_fields = ["name", "description"]
    ordering_fields = ["created_at", "updated_at", "price", "duration_days", "name"]
    ordering = ["price", "duration_days"]
    
    def get_serializer_class(self):
        """Return appropriate serializer based on action."""
        if self.action in ["create", "update", "partial_update"]:
            return SubscriptionCreateUpdateSerializer
        return SubscriptionSerializer
    
    def retrieve(self, request, *args, **kwargs):
        """Retrieve a single subscription with proper response handling."""
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        
        return Response(serializer.data)
    
    def list(self, request, *args, **kwargs):
        """List subscriptions with proper response handling."""
        queryset = self.filter_queryset(self.get_queryset())
        
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(queryset, many=True)
        return Response({
            "success": True,
            "message": "Subscription plans retrieved successfully.",
            "data": serializer.data
        })
    
    def create(self, request, *args, **kwargs):
        """Create a new subscription with proper response handling."""
        serializer = self.get_serializer(data=request.data)
        
        if serializer.is_valid():
            subscription = serializer.save(created_by=request.user)
            response_serializer = SubscriptionSerializer(subscription)
            
            return Response({
                "success": True,
                "message": "Subscription plan created successfully.",
                "data": response_serializer.data
            }, status=status.HTTP_201_CREATED)
        
        return Response({
            "success": False,
            "message": "Failed to create subscription plan.",
            "errors": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)
    
    def update(self, request, *args, **kwargs):
        """Update a subscription with proper response handling."""
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        
        if serializer.is_valid():
            subscription = serializer.save(updated_by=request.user)
            response_serializer = SubscriptionSerializer(subscription)
            
            return Response({
                "success": True,
                "message": "Subscription plan updated successfully.",
                "data": response_serializer.data
            })
        
        return Response({
            "success": False,
            "message": "Failed to update subscription plan.",
            "errors": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)
    
    def destroy(self, request, *args, **kwargs):
        """Soft delete a subscription."""
        instance = self.get_object()
        instance.delete()  # Soft delete
        
        return Response({
            "success": True,
            "message": "Subscription plan deleted successfully."
        }, status=status.HTTP_200_OK)
    
    @action(detail=False, methods=["get"])
    def statistics(self, request):
        """Get subscription statistics."""
        # Total subscriptions
        total_subscriptions = Subscription.objects.count()
        active_subscriptions = Subscription.objects.filter(is_active=True).count()
        
        # User subscriptions stats
        total_user_subscriptions = UserSubscription.objects.count()
        active_user_subscriptions = UserSubscription.objects.filter(
            status=UserSubscription.Status.ACTIVE
        ).count()
        
        # Revenue stats
        total_revenue = UserSubscription.objects.aggregate(
            total=Sum('price_paid')
        )['total'] or 0
        
        # Most popular plan
        most_popular = Subscription.objects.annotate(
            subscription_count=Count('user_subscriptions')
        ).order_by('-subscription_count').first()
        
        most_popular_data = None
        if most_popular:
            most_popular_data = {
                "id": most_popular.id,
                "name": most_popular.name,
                "price": str(most_popular.price),
                "subscription_count": most_popular.subscription_count
            }
        
        return Response({
            "success": True,
            "data": {
                "total_subscriptions": total_subscriptions,
                "active_subscriptions": active_subscriptions,
                "total_user_subscriptions": total_user_subscriptions,
                "active_user_subscriptions": active_user_subscriptions,
                "total_revenue": str(total_revenue),
                "most_popular_plan": most_popular_data
            }
        })
    
    @action(detail=True, methods=["post"])
    def toggle_status(self, request, pk=None):
        """Toggle subscription active status."""
        subscription = self.get_object()
        subscription.is_active = not subscription.is_active
        subscription.save()
        
        serializer = self.get_serializer(subscription)
        return Response({
            "success": True,
            "message": f"Subscription plan {'activated' if subscription.is_active else 'deactivated'} successfully.",
            "data": serializer.data
        })
    
    @action(detail=False, methods=["get"])
    def active(self, request):
        """Get all active subscription plans."""
        active_plans = self.queryset.filter(is_active=True)
        serializer = self.get_serializer(active_plans, many=True)
        
        return Response({
            "success": True,
            "data": serializer.data
        })


class UserSubscriptionViewSet(viewsets.ModelViewSet):
    """ViewSet for managing user subscriptions."""
    
    queryset = UserSubscription.objects.select_related(
        'user', 'subscription'
    ).prefetch_related('subscription__features').all()
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["status", "user", "subscription"]
    search_fields = ["user__email", "user__name", "subscription__name"]
    ordering_fields = ["created_at", "start_date", "end_date", "price_paid"]
    ordering = ["-start_date"]
    
    def get_serializer_class(self):
        """Return appropriate serializer based on action."""
        if self.action in ["create", "update", "partial_update"]:
            return UserSubscriptionCreateUpdateSerializer
        return UserSubscriptionSerializer
    
    def create(self, request, *args, **kwargs):
        """Create a new user subscription."""
        serializer = self.get_serializer(data=request.data)
        
        if serializer.is_valid():
            user_subscription = serializer.save(created_by=request.user)
            response_serializer = UserSubscriptionSerializer(user_subscription)
            
            return Response({
                "success": True,
                "message": "User subscription created successfully.",
                "data": response_serializer.data
            }, status=status.HTTP_201_CREATED)
        
        return Response({
            "success": False,
            "message": "Failed to create user subscription.",
            "errors": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)
    
    def update(self, request, *args, **kwargs):
        """Update a user subscription."""
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        
        if serializer.is_valid():
            user_subscription = serializer.save(updated_by=request.user)
            response_serializer = UserSubscriptionSerializer(user_subscription)
            
            return Response({
                "success": True,
                "message": "User subscription updated successfully.",
                "data": response_serializer.data
            })
        
        return Response({
            "success": False,
            "message": "Failed to update user subscription.",
            "errors": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        """Cancel a user subscription."""
        user_subscription = self.get_object()
        user_subscription.status = UserSubscription.Status.CANCELLED
        user_subscription.save()
        
        serializer = self.get_serializer(user_subscription)
        return Response({
            "success": True,
            "message": "Subscription cancelled successfully.",
            "data": serializer.data
        })
    
    @action(detail=True, methods=["post"])
    def activate(self, request, pk=None):
        """Activate a user subscription."""
        user_subscription = self.get_object()
        user_subscription.status = UserSubscription.Status.ACTIVE
        user_subscription.save()
        
        serializer = self.get_serializer(user_subscription)
        return Response({
            "success": True,
            "message": "Subscription activated successfully.",
            "data": serializer.data
        })
    
    @action(detail=False, methods=["get"])
    def expiring_soon(self, request):
        """Get subscriptions expiring in the next 7 days."""
        today = timezone.now().date()
        expiring_date = today + timezone.timedelta(days=7)
        
        expiring_subscriptions = self.queryset.filter(
            status=UserSubscription.Status.ACTIVE,
            end_date__lte=expiring_date,
            end_date__gte=today
        )
        
        serializer = self.get_serializer(expiring_subscriptions, many=True)
        return Response({
            "success": True,
            "data": serializer.data
        })
    
    @action(detail=False, methods=["get"])
    def my_subscriptions(self, request):
        """Get current user's subscriptions."""
        user_subscriptions = self.queryset.filter(user=request.user)
        serializer = self.get_serializer(user_subscriptions, many=True)
        
        return Response({
            "success": True,
            "data": serializer.data
        })
