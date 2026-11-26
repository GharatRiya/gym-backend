from rest_framework import viewsets, filters, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAdminUser, AllowAny
from django_filters.rest_framework import DjangoFilterBackend
from .models import Trainer
from .serializers import TrainerSerializer, TrainerListSerializer
from django.utils import timezone
from apps.appointments.models import Appointment
from datetime import datetime


class TrainerViewSet(viewsets.ModelViewSet):
    
    queryset = Trainer.objects.all()
    serializer_class = TrainerSerializer
    permission_classes = [IsAdminUser]
    # pagination_class uses the default from settings.py (DefaultPageNumberPagination)
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    
    # Filtering
    filterset_fields = ['is_active', 'brand', 'specialization']
    
    # Search
    search_fields = ['first_name', 'last_name', 'email', 'phone', 'specialization']
    
    # Ordering
    ordering_fields = ['first_name', 'last_name', 'email', 'hourly_rate', 'created_at']
    ordering = ['first_name', 'last_name']
    
    def get_serializer_class(self):
        """Use lightweight serializer for list action"""
        if self.action == 'list':
            return TrainerListSerializer
        return TrainerSerializer
    
    def get_queryset(self):
        """
        Optionally filter trainers by brand if brand_id query param is provided.
        """
        queryset = super().get_queryset()
        
        # Filter by brand if provided in query params
        brand_id = self.request.query_params.get('brand_id')
        if brand_id:
            queryset = queryset.filter(brand_id=brand_id)
        
        # Show only active trainers if 'active_only' param is true
        active_only = self.request.query_params.get('active_only')
        if active_only and active_only.lower() == 'true':
            queryset = queryset.filter(is_active=True)
        
        return queryset
    
    @action(detail=True, methods=['post'])
    def activate(self, request, pk=None):
        """Activate a trainer"""
        trainer = self.get_object()
        trainer.is_active = True
        trainer.save()
        serializer = self.get_serializer(trainer)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def deactivate(self, request, pk=None):
        """Deactivate a trainer"""
        trainer = self.get_object()
        trainer.is_active = False
        trainer.save()
        serializer = self.get_serializer(trainer)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def active(self, request):
        """Get only active trainers"""
        queryset = self.get_queryset().filter(is_active=True)
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = TrainerListSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = TrainerListSerializer(queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def appointments(self, request, pk=None):
        """Get all appointments for a specific trainer"""
        from apps.appointments.serializers import AppointmentSerializer
        
        trainer = self.get_object()
        appointments = trainer.trainer_appointments.all()
        
        # Filter by status if provided
        status_filter = request.query_params.get('status')
        if status_filter:
            appointments = appointments.filter(status=status_filter)
        
        page = self.paginate_queryset(appointments)
        if page is not None:
            serializer = AppointmentSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = AppointmentSerializer(appointments, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'], permission_classes=[AllowAny])
    def available(self, request):
        """Return trainers available for a given date/slot/service."""
        date_str = request.query_params.get('appointment_date')
        slot = request.query_params.get('slot')
        service = request.query_params.get('service')

        if not date_str:
            return Response({
                "success": False,
                "message": "Missing required query param: appointment_date"
            }, status=status.HTTP_400_BAD_REQUEST)

        try:
            appointment_date = datetime.strptime(date_str, "%Y-%m-%d").date()
        except Exception:
            return Response({
                "success": False,
                "message": "Invalid date format. Use YYYY-MM-DD"
            }, status=status.HTTP_400_BAD_REQUEST)

        trainers_qs = self.get_queryset().filter(is_active=True)

        # Filter by service if provided (services stored as JSON list)
        if service:
            trainers_qs = trainers_qs.filter(services__contains=[service])

        # If slot provided, exclude trainers that already have an appointment at that date/slot
        if slot:
            booked_trainer_ids = Appointment.objects.filter(
                appointment_date=appointment_date,
                slot=slot,
            ).exclude(status__in=[Appointment.Status.CANCELLED]).values_list('trainer_id', flat=True)

            trainers_qs = trainers_qs.exclude(id__in=booked_trainer_ids)

        # Paginate if needed
        page = self.paginate_queryset(trainers_qs)
        if page is not None:
            serializer = TrainerListSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = TrainerListSerializer(trainers_qs, many=True)
        return Response({"success": True, "data": serializer.data}, status=status.HTTP_200_OK)
