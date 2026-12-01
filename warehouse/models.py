from django.db import models


class Location(models.Model):
    code = models.CharField(max_length=2, unique=True)
    is_transfer_point = models.BooleanField(default=False)

    def __str__(self):
        return self.code

class Pallet(models.Model):
    pallet_number = models.CharField(max_length=50, unique=True)
    barcode = models.CharField(max_length=100, unique=True)
    product_name = models.CharField(max_length=200)
    quantity = models.PositiveIntegerField()

    # Enforces a maximum of one pallet per storage location.
    location = models.OneToOneField(
        Location,
        on_delete=models.PROTECT,
        related_name="pallet"
    )

    loaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantity__gt=0),
                name="valid_pallet_quantity"
            )
        ]

    def __str__(self):
        return self.pallet_number
    
class Shuttle(models.Model):
    identifier = models.CharField(max_length=50, unique=True)
    status = models.CharField(max_length=50, default="Idle")
    battery_percentage = models.PositiveIntegerField(default=100)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(battery_percentage__gte=0,
                                   battery_percentage__lte=100),
                name="valid_battery_percentage"
            )
        ]

    def __str__(self):
        return self.identifier

class OccupancyHistory(models.Model):
    date = models.DateField(unique=True)
    occupied_count = models.PositiveIntegerField()

    class Meta:
        ordering = ["date"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    occupied_count__gte=0,
                    occupied_count__lte=24
                ),
                name="valid_occupied_count"
            )
        ]

    def __str__(self):
        return f"{self.date}: {self.occupied_count}"