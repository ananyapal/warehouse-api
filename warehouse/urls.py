from django.urls import path
from warehouse import views


urlpatterns = [
    # Warehouse operations.
    path("locations/", views.get_locations, name="locations"),
    path("shuttle/", views.get_shuttle, name="shuttle"),
    path("dashboard/", views.get_dashboard, name="dashboard"),
    path("load/", views.load_pallet, name="load"),
    path("unload/", views.unload_pallet, name="unload"),

    # Authentication.
    path("login/", views.login_user, name="login"),
    path("logout/", views.logout_user, name="logout"),
    path("me/", views.get_current_user, name="me"),

    # User administration.
    path("users/", views.manage_users, name="users"),
    path("users/<int:user_id>/", views.update_user, name="update-user"),
    path(
        "users/<int:user_id>/reset-password/",
        views.reset_password,
        name="reset-password"
    ),
    path("health/", views.health_check, name="health"),
]