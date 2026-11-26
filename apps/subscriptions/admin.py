from django.contrib import admin
from .models import Subscription, SubscriptionFeature, UserSubscription


class SubscriptionFeatureInline(admin.TabularInline):
    """Inline admin for subscription features."""
    model = SubscriptionFeature
    extra = 1
    fields = ('name', 'description', 'is_available')


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    """Admin interface for Subscription model."""
    list_display = (
        'name',
        'price',
        'duration_days',
        'is_active',
        'active_features_count',
        'created_at',
    )
    list_filter = ('is_active', 'created_at', 'duration_days')
    search_fields = ('name', 'description')
    ordering = ('price', 'duration_days')
    inlines = [SubscriptionFeatureInline]
    readonly_fields = ('created_at', 'updated_at', 'created_by', 'updated_by')
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'price', 'duration_days', 'description', 'is_active')
        }),
        ('Audit Information', {
            'fields': ('created_at', 'updated_at', 'created_by', 'updated_by'),
            'classes': ('collapse',)
        }),
    )


@admin.register(SubscriptionFeature)
class SubscriptionFeatureAdmin(admin.ModelAdmin):
    """Admin interface for SubscriptionFeature model."""
    list_display = ('name', 'subscription', 'is_available')
    list_filter = ('is_available', 'subscription')
    search_fields = ('name', 'description', 'subscription__name')
    ordering = ('subscription', 'name')


@admin.register(UserSubscription)
class UserSubscriptionAdmin(admin.ModelAdmin):
    """Admin interface for UserSubscription model."""
    list_display = (
        'user',
        'subscription',
        'start_date',
        'end_date',
        'status',
        'price_paid',
        'days_remaining',
    )
    list_filter = ('status', 'start_date', 'end_date')
    search_fields = ('user__email', 'user__name', 'subscription__name', 'notes')
    ordering = ('-start_date',)
    readonly_fields = (
        'is_expired',
        'days_remaining',
        'created_at',
        'updated_at',
        'created_by',
        'updated_by'
    )
    
    fieldsets = (
        ('Subscription Details', {
            'fields': ('user', 'subscription', 'start_date', 'end_date', 'status')
        }),
        ('Payment Information', {
            'fields': ('price_paid', 'notes')
        }),
        ('Status Information', {
            'fields': ('is_expired', 'days_remaining'),
            'classes': ('collapse',)
        }),
        ('Audit Information', {
            'fields': ('created_at', 'updated_at', 'created_by', 'updated_by'),
            'classes': ('collapse',)
        }),
    )
