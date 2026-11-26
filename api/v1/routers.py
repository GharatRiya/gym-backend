from rest_framework.routers import DefaultRouter
from apps.brand.views import BrandViewSet
from apps.users.views import UserViewSet
from apps.subscriptions.views import SubscriptionViewSet
from apps.trainers.views import TrainerViewSet

router = DefaultRouter()
router.register(r"brands", BrandViewSet, basename="brand")
router.register(r"users", UserViewSet, basename="user")
router.register(r"subscriptions", SubscriptionViewSet, basename="subscription")
router.register(r"trainers", TrainerViewSet, basename="trainer")

urlpatterns = router.urls
