from datetime import timedelta

from django.db import transaction, IntegrityError
from django.shortcuts import get_object_or_404
from django.utils import timezone

from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from warehouse.models import Location, Pallet, Shuttle, OccupancyHistory
from warehouse.serializers import (
    LocationSerializer,
    ShuttleSerializer,
    LoadPalletSerializer,
    UnloadPalletSerializer,
    PalletSerializer
)
from django.contrib.auth.models import User, Group

from warehouse.serializers import (
    UserSerializer,
    CreateUserSerializer,
    UpdateUserSerializer,
    ResetPasswordSerializer
)

from django.contrib.auth import authenticate
from rest_framework.authtoken.models import Token
from rest_framework.decorators import permission_classes
from rest_framework.permissions import AllowAny

from warehouse.permissions import (
    get_user_role,
    CanManageStock,
    CanViewDashboard,
    IsWarehouseAdmin
)
from warehouse.serializers import LoginSerializer

@api_view(["GET"])
def get_locations(request):
    # Retrieve locations and related pallets in a single SQL JOIN,
    # avoiding additional queries for each location.
    locations = Location.objects.select_related("pallet").all()

    # many=True allows the serializer to process multiple objects.
    serializer = LocationSerializer(locations, many=True)

    return Response(serializer.data)


@api_view(["GET"])
def get_shuttle(request):
    # Retrieve the stored shuttle or return HTTP 404 if it is missing.
    shuttle = get_object_or_404(Shuttle, identifier="S001")

    serializer = ShuttleSerializer(shuttle)

    return Response(serializer.data)


@api_view(["GET"])
@permission_classes([CanViewDashboard])
def get_dashboard(request):
    # Exclude the transfer point from the total storage capacity.
    capacity = Location.objects.filter(
        is_transfer_point=False
    ).count()

    occupied = Pallet.objects.count()

    # Seven-day window, including today.
    today = timezone.localdate()
    start_date = today - timedelta(days=6)

    records = OccupancyHistory.objects.filter(
        date__range=(start_date, today)
    )

    # Build a dictionary for quick occupancy lookups by date.
    history_by_date = {
        record.date: record.occupied_count
        for record in records
    }

    # Find the most recent record before the chart period
    # in case the first day has no stored occupancy value.
    previous_record = OccupancyHistory.objects.filter(
        date__lt=start_date
    ).order_by("-date").first()

    # None represents unknown occupancy, not an empty warehouse.
    last_count = (
        previous_record.occupied_count
        if previous_record else None
    )

    history = []

    for offset in range(7):
        date = start_date + timedelta(days=offset)

        # Carry forward the last known occupancy on days without activity.
        last_count = history_by_date.get(date, last_count)

        # Today's occupancy comes directly from the current pallet count.
        if date == today:
            last_count = occupied

        history.append({
            "date": date.isoformat(),
            "occupied_count": last_count,
            "free_count": (
                capacity - last_count
                if last_count is not None else None
            )
        })

    # Return calculated statistics directly as a dictionary
    # since the response does not represent a single model.
    return Response({
        "capacity": capacity,
        "occupied_count": occupied,
        "free_count": capacity - occupied,
        "history": history
    })


def update_occupancy_history():
    # Create today's history record or update it if it already exists.
    # Called whenever pallets are loaded or unloaded.
    OccupancyHistory.objects.update_or_create(
        date=timezone.localdate(),
        defaults={
            "occupied_count": Pallet.objects.count()
        }
    )


@api_view(["POST"])
@permission_classes([CanManageStock])
def load_pallet(request):
    # Pass the parsed request body to the input serializer.
    serializer = LoadPalletSerializer(data=request.data)

    # Validate input fields and automatically return HTTP 400
    # through DRF if validation fails.
    serializer.is_valid(raise_exception=True)

    # Use validated and normalized input for database operations.
    data = serializer.validated_data

    try:
        # Commit pallet creation and history updates together,
        # or roll back both if an operation fails.
        with transaction.atomic():

            # Use A1 as a shared lock to serialize stock operations.
            # Row-level locking is supported by PostgreSQL, not SQLite.
            Location.objects.select_for_update().get(code="A1")

            # Resolve the destination code to a Location object.
            location = get_object_or_404(
                Location,
                code=data["destination"]
            )

            # Validate warehouse-specific business rules.
            if location.is_transfer_point:
                return Response(
                    {"error": "Cannot store pallets at the transfer point."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            if Pallet.objects.filter(location=location).exists():
                return Response(
                    {"error": "Destination is already occupied."},
                    status=status.HTTP_409_CONFLICT
                )

            # Check identifier uniqueness before attempting an insert
            # to provide specific error messages to the client.
            if Pallet.objects.filter(
                pallet_number=data["pallet_number"]
            ).exists():
                return Response(
                    {"error": "Pallet number already exists."},
                    status=status.HTTP_409_CONFLICT
                )

            if Pallet.objects.filter(barcode=data["barcode"]).exists():
                return Response(
                    {"error": "Barcode already exists."},
                    status=status.HTTP_409_CONFLICT
                )

            pallet = Pallet.objects.create(
                pallet_number=data["pallet_number"],
                barcode=data["barcode"],
                product_name=data["product_name"],
                quantity=data["quantity"],
                location=location
            )

            update_occupancy_history()

    except IntegrityError:
        # Handle database constraint violations, including conflicting
        # inserts that may occur despite application-level checks.
        return Response(
            {"error": "Unable to load pallet due to a data conflict."},
            status=status.HTTP_409_CONFLICT
        )

    # Serialize the newly created pallet and return HTTP 201.
    return Response(
        PalletSerializer(pallet).data,
        status=status.HTTP_201_CREATED
    )


@api_view(["POST"])
@permission_classes([CanManageStock])
def unload_pallet(request):
    # Validate and normalize the incoming location code.
    serializer = UnloadPalletSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    data = serializer.validated_data

    # Remove the pallet and update history in a single transaction.
    with transaction.atomic():

        # Shared lock for stock operations on PostgreSQL.
        # select_for_update() has no locking effect in SQLite.
        Location.objects.select_for_update().get(code="A1")

        location = get_object_or_404(
            Location,
            code=data["location"]
        )

        if location.is_transfer_point:
            return Response(
                {"error": "Cannot unload from the transfer point."},
                status=status.HTTP_400_BAD_REQUEST
            )

        pallet = Pallet.objects.filter(location=location).first()

        if pallet is None:
            return Response(
                {"error": "Location is already empty."},
                status=status.HTTP_409_CONFLICT
            )

        # Capture pallet details before removing it from inventory.
        pallet_data = PalletSerializer(pallet).data

        # Unloading removes the pallet, not the storage location.
        pallet.delete()

        update_occupancy_history()

    return Response({
        "message": "Pallet unloaded successfully.",
        "pallet": pallet_data,
        "source": location.code,
        "transfer_point": "A1"
    }, status=status.HTTP_200_OK)

@api_view(["POST"])
@permission_classes([AllowAny])
def login_user(request):
    serializer = LoginSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    data = serializer.validated_data

    # Verify credentials using Django's authentication system.
    user = authenticate(
        request=request,
        username=data["username"],
        password=data["password"]
    )

    if user is None:
        return Response(
            {"error": "Invalid username or password."},
            status=status.HTTP_401_UNAUTHORIZED
        )

    role = get_user_role(user)

    if role is None:
        return Response(
            {"error": "No application role assigned."},
            status=status.HTTP_403_FORBIDDEN
        )

    # Reuse the user's existing token or create a new one.
    token, _ = Token.objects.get_or_create(user=user)

    return Response({
        "token": token.key,
        "username": user.username,
        "role": role
    })

@api_view(["POST"])
def logout_user(request):
    # Revoke the token used to authenticate the request.
    request.auth.delete()

    return Response({
        "message": "Logged out successfully."
    })

@api_view(["GET"])
def get_current_user(request):
    # DRF populates request.user after successful authentication.
    user = request.user

    return Response({
        "id": user.id,
        "username": user.username,
        "role": get_user_role(user)
    })

@api_view(["GET", "POST"])
@permission_classes([IsWarehouseAdmin])
def manage_users(request):
    # Return all warehouse user accounts.
    if request.method == "GET":
        users = User.objects.filter(
            groups__name__in=["admin", "auditor", "technician"]
        ).distinct().order_by("username")

        return Response(UserSerializer(users, many=True).data)

    serializer = CreateUserSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    if User.objects.filter(username=data["username"]).exists():
        return Response(
            {"error": "Username already exists."},
            status=status.HTTP_409_CONFLICT
        )

    try:
        with transaction.atomic():
            # Django hashes the password through create_user().
            user = User.objects.create_user(
                username=data["username"],
                password=data["password"]
            )

            group, _ = Group.objects.get_or_create(
                name=data["role"]
            )

            user.groups.set([group])

    except IntegrityError:
        return Response(
            {"error": "Unable to create user due to a data conflict."},
            status=status.HTTP_409_CONFLICT
        )

    return Response(
        UserSerializer(user).data,
        status=status.HTTP_201_CREATED
    )


@api_view(["PATCH"])
@permission_classes([IsWarehouseAdmin])
def update_user(request, user_id):
    user = get_object_or_404(User, id=user_id)

    # Protect admin and non-warehouse accounts from modification.
    if (
        get_user_role(user) not in ["auditor", "technician"]
        or user.groups.filter(name="admin").exists()
        or user.is_superuser
        or user.is_staff
    ):
        return Response(
            {"error": "This account cannot be modified."},
            status=status.HTTP_403_FORBIDDEN
        )

    serializer = UpdateUserSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    if not data:
        return Response(
            {"error": "No account changes provided."},
            status=status.HTTP_400_BAD_REQUEST
        )

    with transaction.atomic():
        changed = False

        # Update the assigned role.
        if "role" in data and data["role"] != get_user_role(user):
            group, _ = Group.objects.get_or_create(
                name=data["role"]
            )
            user.groups.set([group])
            changed = True

        # Deactivate or reactivate the account.
        if "is_active" in data and data["is_active"] != user.is_active:
            user.is_active = data["is_active"]
            user.save(update_fields=["is_active"])
            changed = True

        # Revoke existing authentication when access changes.
        if changed:
            Token.objects.filter(user=user).delete()

    return Response(UserSerializer(user).data)


@api_view(["POST"])
@permission_classes([IsWarehouseAdmin])
def reset_password(request, user_id):
    user = get_object_or_404(User, id=user_id)

    if (
        get_user_role(user) not in ["auditor", "technician"]
        or user.groups.filter(name="admin").exists()
        or user.is_superuser
        or user.is_staff
    ):
        return Response(
            {"error": "This account cannot be modified."},
            status=status.HTTP_403_FORBIDDEN
        )

    serializer = ResetPasswordSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    with transaction.atomic():
        # Hash the replacement password and revoke the existing token.
        user.set_password(serializer.validated_data["password"])
        user.save(update_fields=["password"])

        Token.objects.filter(user=user).delete()

    return Response({
        "message": "Password reset successfully."
    })

@api_view(["GET"])
@permission_classes([AllowAny])
def health_check(request):
    return Response({"status": "ok"})