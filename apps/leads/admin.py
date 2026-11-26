from django.contrib import admin
from .models import Lead, Offer


@admin.register(Lead)
class LeadAdmin(admin.ModelAdmin):
    list_display = ("name", "phone", "status", "lead_source", "assigned_to", "created_at")
    list_filter = ("status", "lead_source", "gender", "created_at")
    search_fields = ("name", "phone", "email")
    date_hierarchy = "created_at"
    ordering = ("-created_at",)
    
    fieldsets = (
        ("Basic Information", {
            "fields": ("name", "phone", "email", "gender", "age")
        }),
        ("Lead Details", {
            "fields": ("goal", "preferred_time", "plan_interested")
        }),
        ("Tracking", {
            "fields": ("lead_source", "status", "assigned_to", "follow_up_date", "last_contacted_at")
        }),
        ("Additional", {
            "fields": ("notes",)
        }),
    )


@admin.register(Offer)
class OfferAdmin(admin.ModelAdmin):
    list_display = ("title", "offer_type", "is_active", "valid_from", "valid_until", "current_uses", "max_uses")
    list_filter = ("offer_type", "is_active", "valid_from", "valid_until")
    search_fields = ("title", "description")
    date_hierarchy = "created_at"
    
    fieldsets = (
        ("Basic Information", {
            "fields": ("title", "description", "offer_type")
        }),
        ("Discount Details", {
            "fields": ("discount_percentage", "discount_amount")
        }),
        ("Validity", {
            "fields": ("valid_from", "valid_until", "is_active")
        }),
        ("Usage Limits", {
            "fields": ("max_uses", "current_uses")
        }),
        ("Terms", {
            "fields": ("terms_and_conditions",)
        }),
    )
    readonly_fields = ("current_uses",)
