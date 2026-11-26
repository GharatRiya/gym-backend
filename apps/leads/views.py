from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from django.utils import timezone
from .models import Lead, Offer
from .serializers import (
    LeadSerializer,
    LeadCreateUpdateSerializer,
    OfferSerializer,
    OfferCreateUpdateSerializer,
    LeadOfferAssignmentSerializer,
)
from .permissions import IsAuthenticatedOrCreateOnly


class LeadViewSet(viewsets.ModelViewSet):
    """ViewSet for managing gym leads."""
    
    queryset = Lead.objects.all()
    permission_classes = [IsAuthenticatedOrCreateOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["status", "lead_source", "gender", "assigned_to"]
    search_fields = ["name", "phone", "email"]
    ordering_fields = ["created_at", "updated_at", "follow_up_date", "name"]
    ordering = ["-created_at"]
    
    def get_serializer_class(self):
        """Return appropriate serializer based on action."""
        if self.action in ["create", "update", "partial_update"]:
            return LeadCreateUpdateSerializer
        return LeadSerializer
    
    def create(self, request, *args, **kwargs):
        """Create a new lead with proper response handling."""
        serializer = self.get_serializer(data=request.data)
        
        if serializer.is_valid():
            # Set created_by if user is authenticated
            if request.user.is_authenticated:
                lead = serializer.save(created_by=request.user)
            else:
                lead = serializer.save()
            
            response_serializer = LeadSerializer(lead)
            return Response({
                "success": True,
                "message": "Lead created successfully.",
                "data": response_serializer.data
            }, status=status.HTTP_201_CREATED)
        
        return Response({
            "success": False,
            "message": "Failed to create lead.",
            "errors": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)
    
    def perform_create(self, serializer):
        """Set created_by when creating a lead (if user is authenticated)."""
        # Allow anonymous users to create leads from contact form
        if self.request.user.is_authenticated:
            serializer.save(created_by=self.request.user)
        else:
            serializer.save()
    
    def update(self, request, *args, **kwargs):
        """Update a lead with proper response handling."""
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        
        if serializer.is_valid():
            lead = serializer.save(updated_by=request.user)
            response_serializer = LeadSerializer(lead)
            return Response({
                "success": True,
                "message": "Lead updated successfully.",
                "data": response_serializer.data
            })
        
        return Response({
            "success": False,
            "message": "Failed to update lead.",
            "errors": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)
    
    def perform_update(self, serializer):
        """Set updated_by when updating a lead."""
        serializer.save(updated_by=self.request.user)
    
    @action(detail=True, methods=["post"])
    def convert(self, request, pk=None):
        """Mark a lead as converted."""
        lead = self.get_object()
        lead.status = Lead.Status.CONVERTED
        lead.save()
        
        serializer = self.get_serializer(lead)
        return Response({
            "message": "Lead successfully converted to member.",
            "data": serializer.data
        })
    
    @action(detail=True, methods=["post"])
    def contact(self, request, pk=None):
        """Update last contacted timestamp for existing lead."""
        lead = self.get_object()
        lead.last_contacted_at = timezone.now()
        lead.status = Lead.Status.CONTACTED
        
        # Save notes if provided
        if 'notes' in request.data:
            lead.notes = request.data.get('notes')
        
        lead.save()
        
        serializer = self.get_serializer(lead)
        return Response({
            "success": True,
            "message": "Lead contact recorded.",
            "data": serializer.data
        })
    
    @action(detail=False, methods=["post"], url_path="contact-form")
    def contact_form(self, request):
        """Public endpoint for contact form submissions (creates new lead)."""
        serializer = LeadCreateUpdateSerializer(data=request.data)
        
        if serializer.is_valid():
            # Create lead without authentication requirement
            lead = serializer.save()
            
            response_serializer = LeadSerializer(lead)
            return Response({
                "message": "Thank you for contacting us! We will get back to you soon.",
                "data": response_serializer.data
            }, status=status.HTTP_201_CREATED)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=["get"])
    def statistics(self, request):
        """Get lead statistics."""
        total_leads = Lead.objects.count()
        status_breakdown = {}
        
        for status_value, status_label in Lead.Status.choices:
            count = Lead.objects.filter(status=status_value).count()
            status_breakdown[status_value] = {
                "label": status_label,
                "count": count
            }
        
        source_breakdown = {}
        for source_value, source_label in Lead.LeadSource.choices:
            count = Lead.objects.filter(lead_source=source_value).count()
            source_breakdown[source_value] = {
                "label": source_label,
                "count": count
            }
        
        return Response({
            "total_leads": total_leads,
            "status_breakdown": status_breakdown,
            "source_breakdown": source_breakdown,
        })
    
    @action(detail=False, methods=["get"])
    def follow_ups(self, request):
        """Get leads that need follow-up."""
        today = timezone.now().date()
        leads = Lead.objects.filter(
            follow_up_date__lte=today,
            status__in=[Lead.Status.NEW, Lead.Status.CONTACTED, Lead.Status.QUALIFIED]
        )
        
        serializer = self.get_serializer(leads, many=True)
        return Response({
            "count": leads.count(),
            "leads": serializer.data
        })
    
    @action(detail=True, methods=["post"])
    def assign_offer(self, request, pk=None):
        """Assign an offer to this lead."""
        lead = self.get_object()
        offer_id = request.data.get("offer_id")
        
        try:
            offer = Offer.objects.get(id=offer_id)
            if not offer.is_valid:
                return Response(
                    {"error": "This offer is not currently valid."},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            lead.offers.add(offer)
            offer.current_uses += 1
            offer.save()
            
            return Response({
                "message": f"Offer '{offer.title}' assigned to lead.",
                "lead": LeadSerializer(lead).data
            })
        except Offer.DoesNotExist:
            return Response(
                {"error": "Offer not found."},
                status=status.HTTP_404_NOT_FOUND
            )


class OfferViewSet(viewsets.ModelViewSet):
    """ViewSet for managing offers."""
    
    queryset = Offer.objects.all()
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["offer_type", "is_active"]
    search_fields = ["title", "description"]
    ordering_fields = ["created_at", "valid_from", "valid_until"]
    ordering = ["-created_at"]
    
    def get_serializer_class(self):
        """Return appropriate serializer based on action."""
        if self.action in ["create", "update", "partial_update"]:
            return OfferCreateUpdateSerializer
        return OfferSerializer
    
    def perform_create(self, serializer):
        """Set created_by when creating an offer."""
        serializer.save(created_by=self.request.user)
    
    def perform_update(self, serializer):
        """Set updated_by when updating an offer."""
        serializer.save(updated_by=self.request.user)
    
    @action(detail=False, methods=["get"])
    def active(self, request):
        """Get all currently active and valid offers."""
        from django.utils import timezone
        today = timezone.now().date()
        
        offers = Offer.objects.filter(
            is_active=True,
            valid_from__lte=today,
            valid_until__gte=today
        ).exclude(
            max_uses__isnull=False,
            current_uses__gte=models.F("max_uses")
        )
        
        serializer = self.get_serializer(offers, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=["post"])
    def assign_to_leads(self, request, pk=None):
        """Assign this offer to multiple leads."""
        offer = self.get_object()
        
        serializer = LeadOfferAssignmentSerializer(data={
            "offer_id": pk,
            "lead_ids": request.data.get("lead_ids", [])
        })
        
        if serializer.is_valid():
            lead_ids = serializer.validated_data["lead_ids"]
            leads = Lead.objects.filter(id__in=lead_ids)
            
            offer.leads.add(*leads)
            offer.current_uses += len(leads)
            offer.save()
            
            return Response({
                "message": f"Offer assigned to {len(leads)} leads.",
                "offer": OfferSerializer(offer).data
            })
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=["get"])
    def leads(self, request, pk=None):
        """Get all leads associated with this offer."""
        offer = self.get_object()
        leads = offer.leads.all()
        
        serializer = LeadSerializer(leads, many=True)
        return Response({
            "count": leads.count(),
            "leads": serializer.data
        })
