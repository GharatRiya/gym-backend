from rest_framework import permissions


class IsSubscriptionOwnerOrAdmin(permissions.BasePermission):
    """
    Custom permission to only allow users to view their own subscriptions
    or admins to view all subscriptions.
    """
    
    def has_object_permission(self, request, view, obj):
        # Admin users can access all subscriptions
        if request.user.user_type == 'admin':
            return True
        
        # Users can only access their own subscriptions
        return obj.user == request.user
