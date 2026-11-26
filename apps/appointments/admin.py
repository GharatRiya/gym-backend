from django.contrib import admin
from .models import Appointment

@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ('user', 'appointment_date', 'start_time', 'end_time', 'status', 'trainer', 'created_at')
    list_filter = ('status', 'appointment_date', 'trainer', 'created_at')
    search_fields = ('user__first_name', 'user__last_name', 'user__email', 'notes')
    ordering = ('-appointment_date', '-start_time')
    readonly_fields = ('created_at', 'updated_at', 'created_by', 'updated_by', 'cancelled_at')
    
    fieldsets = (
        ('Appointment Details', {
            'fields': ('user', 'duration_minutes', 'price', 'trainer', 'appointment_date', 'start_time', 'end_time')
        }),
        ('Status', {
            'fields': ('status', 'notes')
        }),
        ('Cancellation', {
            'fields': ('cancellation_reason', 'cancelled_at'),
            'classes': ('collapse',)
        }),
        ('Reminders', {
            'fields': ('reminder_sent',)
        }),
        ('Audit', {
            'fields': ('created_at', 'updated_at', 'created_by', 'updated_by'),
            'classes': ('collapse',)
        }),
    )
    
    actions = ['mark_confirmed', 'mark_completed', 'mark_cancelled']
    
    def mark_confirmed(self, request, queryset):
        queryset.update(status=Appointment.Status.CONFIRMED)
        self.message_user(request, f"{queryset.count()} appointments marked as confirmed.")
    mark_confirmed.short_description = "Mark selected as Confirmed"
    
    def mark_completed(self, request, queryset):
        queryset.update(status=Appointment.Status.COMPLETED)
        self.message_user(request, f"{queryset.count()} appointments marked as completed.")
    mark_completed.short_description = "Mark selected as Completed"
    
    def mark_cancelled(self, request, queryset):
        from django.utils import timezone
        queryset.update(status=Appointment.Status.CANCELLED, cancelled_at=timezone.now())
        self.message_user(request, f"{queryset.count()} appointments cancelled.")
    mark_cancelled.short_description = "Cancel selected appointments"

