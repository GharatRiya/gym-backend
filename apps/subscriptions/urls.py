from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import SubscriptionViewSet, UserSubscriptionViewSet

router = DefaultRouter()
router.register(r'subscriptions', SubscriptionViewSet, basename='subscription')
router.register(r'user-subscriptions', UserSubscriptionViewSet, basename='user-subscription')

urlpatterns = [
    path("", include(router.urls)),
]
