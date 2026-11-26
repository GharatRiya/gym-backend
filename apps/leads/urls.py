from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import LeadViewSet, OfferViewSet

router = DefaultRouter()
router.register(r'leads', LeadViewSet, basename='lead')
router.register(r'offers', OfferViewSet, basename='offer')

urlpatterns = [
    path("", include(router.urls)),
]
