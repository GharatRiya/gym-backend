from django.contrib import admin
from .models import Trainer


@admin.register(Trainer)
class TrainerAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'first_name',
        'last_name',
        'email',
        'phone',
        'specialization',
        'hourly_rate',
        'is_active',
        'brand',
        'created_at'
    )
    list_filter = ('is_active', 'brand', 'specialization', 'created_at')
    search_fields = ('first_name', 'last_name', 'email', 'phone', 'specialization')
    ordering = ('-created_at',)
    readonly_fields = ('created_at', 'updated_at')
    
    fieldsets = (
        ('Personal Information', {
            'fields': ('first_name', 'last_name', 'email', 'phone')
        }),
        ('Professional Information', {
            'fields': ('specialization', 'bio', 'certifications', 'hourly_rate')
        }),
        ('Status & Brand', {
            'fields': ('is_active', 'brand')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
