from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from django.utils import timezone

from .models import  Appointment
from .serializers import (
    AppointmentSerializer,
    AppointmentCreateUpdateSerializer,
    AppointmentCancelSerializer,
)
# ===========================
# Appointment ViewSet
# ===========================

class AppointmentViewSet(viewsets.ModelViewSet):
    """ViewSet for managing appointments."""
    
    queryset = Appointment.objects.select_related(
        'trainer', 'created_by'
    ).all()
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["trainer", "status", "appointment_date"]
    search_fields = ["name", "phone_number", "notes"]
    ordering_fields = ["appointment_date", "created_at"]
    ordering = ["-appointment_date", "-created_at"]
    
    def get_serializer_class(self):
        """Return appropriate serializer based on action."""
        if self.action in ["create", "update", "partial_update"]:
            return AppointmentCreateUpdateSerializer
        elif self.action == "cancel":
            return AppointmentCancelSerializer
        return AppointmentSerializer
    
    def create(self, request, *args, **kwargs):
        """Create a new appointment with proper response handling."""
        serializer = self.get_serializer(data=request.data)
        
        if serializer.is_valid():
            appointment = serializer.save(created_by=request.user)
            response_serializer = AppointmentSerializer(appointment)
            
            return Response({
                "success": True,
                "message": "Appointment created successfully.",
                "data": response_serializer.data
            }, status=status.HTTP_201_CREATED)
        
        return Response({
            "success": False,
            "message": "Failed to create appointment.",
            "errors": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)
    
    def update(self, request, *args, **kwargs):
        """Update an appointment with proper response handling."""
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        
        # Prevent editing past appointments
        if getattr(instance, 'is_past', False):
            return Response({
                "success": False,
                "message": "Cannot edit past appointments."
            }, status=status.HTTP_400_BAD_REQUEST)
        
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        
        if serializer.is_valid():
            appointment = serializer.save(updated_by=request.user)
            response_serializer = AppointmentSerializer(appointment)
            
            return Response({
                "success": True,
                "message": "Appointment updated successfully.",
                "data": response_serializer.data
            }, status=status.HTTP_200_OK)
        
        return Response({
            "success": False,
            "message": "Failed to update appointment.",
            "errors": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)
    
    def destroy(self, request, *args, **kwargs):
        """Soft delete an appointment."""
        instance = self.get_object()
        instance.delete()  # Soft delete
        
        return Response({
            "success": True,
            "message": "Appointment deleted successfully."
        }, status=status.HTTP_200_OK)
    
    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """Cancel an appointment."""
        appointment = self.get_object()
        
        # Prevent cancelling past appointments
        if appointment.is_past:
            return Response({
                "success": False,
                "message": "Cannot cancel past appointments."
            }, status=status.HTTP_400_BAD_REQUEST)
        
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            reason = serializer.validated_data.get('cancellation_reason', '')
            appointment.cancel(reason=reason)
            
            response_serializer = AppointmentSerializer(appointment)
            return Response({
                "success": True,
                "message": "Appointment cancelled successfully.",
                "data": response_serializer.data
            }, status=status.HTTP_200_OK)
        
        return Response({
            "success": False,
            "message": "Failed to cancel appointment.",
            "errors": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['post'])
    def confirm(self, request, pk=None):
        """Confirm an appointment."""
        appointment = self.get_object()
        appointment.confirm()
        
        serializer = AppointmentSerializer(appointment)
        return Response({
            "success": True,
            "message": "Appointment confirmed successfully.",
            "data": serializer.data
        }, status=status.HTTP_200_OK)
    
    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        """Mark appointment as completed."""
        appointment = self.get_object()
        appointment.complete()
        
        serializer = AppointmentSerializer(appointment)
        return Response({
            "success": True,
            "message": "Appointment marked as completed.",
            "data": serializer.data
        }, status=status.HTTP_200_OK)
    
    
    @action(detail=False, methods=['get'])
    def statistics(self, request):
        """Get appointment statistics."""
        queryset = self.get_queryset()
        
        stats = {
            "total": queryset.count(),
            "pending": queryset.filter(status=Appointment.Status.PENDING).count(),
            "confirmed": queryset.filter(status=Appointment.Status.CONFIRMED).count(),
            "completed": queryset.filter(status=Appointment.Status.COMPLETED).count(),
            "cancelled": queryset.filter(status=Appointment.Status.CANCELLED).count(),
            "upcoming": queryset.filter(
                appointment_date__gte=timezone.now().date()
            ).exclude(
                status__in=[Appointment.Status.CANCELLED]
            ).count(),
        }
        
        return Response({
            "success": True,
            "data": stats
        }, status=status.HTTP_200_OK)

    @action(detail=False, methods=['get'])
    def cancelled(self, request):
        """Get cancelled appointments (includes cancelled_at timestamp)."""
        cancelled_qs = self.get_queryset().filter(status=Appointment.Status.CANCELLED)
        serializer = AppointmentSerializer(cancelled_qs, many=True)
        return Response({
            "success": True,
            "data": serializer.data
        }, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'])
    def update_status(self, request, pk=None):
        """Generic status update endpoint for admin users.

        POST payload: { "status": "confirmed" , "cancellation_reason": "optional" }
        """
        # Only staff/admin can perform generic status updates
        if not request.user.is_staff:
            return Response({"success": False, "message": "Permission denied"}, status=status.HTTP_403_FORBIDDEN)

        appointment = self.get_object()
        new_status = request.data.get('status')

        valid_statuses = [s.value for s in Appointment.Status]
        if new_status not in valid_statuses:
            return Response({"success": False, "message": "Invalid status"}, status=status.HTTP_400_BAD_REQUEST)

        # Handle special status transitions
        if new_status == Appointment.Status.CANCELLED:
            reason = request.data.get('cancellation_reason', '')
            appointment.cancel(reason=reason)
        elif new_status == Appointment.Status.CONFIRMED:
            appointment.confirm()
        elif new_status == Appointment.Status.COMPLETED:
            appointment.complete()
        else:
            # set status directly for other values (like pending)
            appointment.status = new_status
            appointment.save()

        serializer = AppointmentSerializer(appointment)
        return Response({"success": True, "message": "Status updated", "data": serializer.data}, status=status.HTTP_200_OK)

