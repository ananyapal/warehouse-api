from rest_framework.permissions import BasePermission


def get_user_role(user):
    # Retrieve the user's assigned application role.
    return user.groups.filter(
        name__in=["admin", "auditor", "technician"]
    ).values_list("name", flat=True).first()


class CanManageStock(BasePermission):
    # Only admins and technicians can load or unload pallets.
    def has_permission(self, request, view):
        return (
            request.user.is_authenticated
            and get_user_role(request.user) in ["admin", "technician"]
        )


class CanViewDashboard(BasePermission):
    # Historical occupancy is restricted to admins and auditors.
    def has_permission(self, request, view):
        return (
            request.user.is_authenticated
            and get_user_role(request.user) in ["admin", "auditor"]
        )


class IsWarehouseAdmin(BasePermission):
    # Restrict user administration to application admins.
    def has_permission(self, request, view):
        return (
            request.user.is_authenticated
            and get_user_role(request.user) == "admin"
        )