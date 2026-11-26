from rest_framework import permissions


class IsAuthenticatedOrCreateOnly(permissions.BasePermission):
    """
    Custom permission to allow unauthenticated users to create leads (POST)
    and use contact_form action, but require authentication for all other operations.
    """
    
    def has_permission(self, request, view):
        # Allow unauthenticated POST requests for creating leads
        if request.method == 'POST' and view.action == 'create':
            return True
        
        # Allow unauthenticated POST requests for public contact form
        if request.method == 'POST' and view.action == 'contact_form':
            return True
        
        # Require authentication for all other operations
        return request.user and request.user.is_authenticated
