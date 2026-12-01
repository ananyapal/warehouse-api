from rest_framework import serializers
from warehouse.models import Location, Pallet, Shuttle
from django.contrib.auth.models import User
from warehouse.permissions import get_user_role

# Converts Pallet model objects into API-friendly data.
class PalletSerializer(serializers.ModelSerializer):

    class Meta:
        # DRF generates serializer fields from the specified model.
        model = Pallet

        # Only these fields are included in the serialized output.
        fields = [
            "id",
            "pallet_number",
            "barcode",
            "product_name",
            "quantity",
            "loaded_at"
        ]


# Returns each location along with its associated pallet details.
class LocationSerializer(serializers.ModelSerializer):

    # Uses the reverse relationship defined by related_name="pallet"
    # in the Pallet model to retrieve the associated pallet.
    # Returns null in the JSON response if the location is empty.
    # read_only prevents nested pallet creation or modification.
    pallet = PalletSerializer(read_only=True)

    class Meta:
        model = Location
        fields = ["id", "code", "is_transfer_point", "pallet"]


class ShuttleSerializer(serializers.ModelSerializer):

    class Meta:
        model = Shuttle
        fields = [
            "identifier",
            "status",
            "battery_percentage"
        ]


# Validates incoming data for a pallet loading request.
class LoadPalletSerializer(serializers.Serializer):
    pallet_number = serializers.CharField(max_length=50)
    barcode = serializers.CharField(max_length=100)
    product_name = serializers.CharField(max_length=200)
    quantity = serializers.IntegerField(min_value=1)

    # Accepts a location code instead of a Location model object.
    destination = serializers.CharField(max_length=2)

# Validates the source location for an unloading request.
class UnloadPalletSerializer(serializers.Serializer):
    location = serializers.CharField(max_length=2)

# Validates credentials received from the login form.
class LoginSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)

    # Preserve the exact password entered by the user.
    password = serializers.CharField(
        write_only=True,
        trim_whitespace=False
    )

# Returns user details without exposing passwords or tokens.
class UserSerializer(serializers.ModelSerializer):
    role = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "username", "role", "is_active"]

    # Retrieve the role from the user's assigned Django group.
    def get_role(self, obj):
        return get_user_role(obj)


# Validates input for creating a new warehouse account.
class CreateUserSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)

    password = serializers.CharField(
        min_length=12,
        max_length=128,
        write_only=True,
        trim_whitespace=False
    )

    # Admins can create auditor and technician accounts.
    role = serializers.ChoiceField(
        choices=["auditor", "technician"]
    )


# Supports partial updates to role and account access.
class UpdateUserSerializer(serializers.Serializer):
    role = serializers.ChoiceField(
        choices=["auditor", "technician"],
        required=False
    )

    is_active = serializers.BooleanField(required=False)


# Validates a replacement password.
class ResetPasswordSerializer(serializers.Serializer):
    password = serializers.CharField(
        min_length=12,
        max_length=128,
        write_only=True,
        trim_whitespace=False
    )