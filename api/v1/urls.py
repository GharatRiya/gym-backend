from django.urls import path, include
from .routers import urlpatterns as router_urls

urlpatterns = [
    path("", include(router_urls)),
    path("analysis/", include("apps.analysis.urls")),
    path("auth/", include("apps.auths.urls")),
    path("", include("apps.leads.urls")),
    path("", include("apps.subscriptions.urls")),
    path("", include("apps.appointments.urls")),
]
