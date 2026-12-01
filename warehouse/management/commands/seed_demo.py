from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
import os

from django.contrib.auth.models import User, Group
from django.core.management.base import CommandError
from rest_framework.authtoken.models import Token
from warehouse.models import Location, Pallet, Shuttle, OccupancyHistory

class Command(BaseCommand):
    help = "Populate the database with demo warehouse data"

    @transaction.atomic
    def handle(self, *args, **options):
        for row in range(1, 6):
            for column in "ABCDE":
                code = f"{column}{row}"

                Location.objects.get_or_create(
                    code=code,
                    defaults={
                        "is_transfer_point": code == "A1"
                    }
                )

        self.seed_shuttle()

        # Initialize sample stock and history only once.
        if not OccupancyHistory.objects.exists():
            if not Pallet.objects.exists():
                self.seed_pallets()

            self.seed_history()

        self.stdout.write(
            self.style.SUCCESS("Warehouse data initialized.")
        )

        self.seed_users()



    def seed_pallets(self):
        sample_pallets = [
            ("P001", "BC1001", "Laptops", 50, "B1"),
            ("P002", "BC1002", "Monitors", 30, "D1"),
            ("P003", "BC1003", "Keyboards", 100, "A2"),
            ("P004", "BC1004", "Headphones", 80, "C2"),
            ("P005", "BC1005", "Printers", 20, "E3"),
            ("P006", "BC1006", "Mouse", 120, "B4"),
            ("P007", "BC1007", "Tablets", 40, "D4"),
            ("P008", "BC1008", "Speakers", 60, "C5"),
        ]

        for number, barcode, product, quantity, code in sample_pallets:
            location = Location.objects.get(code=code)

            Pallet.objects.get_or_create(
                pallet_number=number,
                defaults={
                    "barcode": barcode,
                    "product_name": product,
                    "quantity": quantity,
                    "location": location,
                }
            )

    def seed_shuttle(self):
        Shuttle.objects.get_or_create(
            identifier="S001",
            defaults={
                "status": "Idle",
                "battery_percentage": 85
            }
        )

    def seed_history(self):
        today = timezone.localdate()

        sample_counts = [5, 8, 6, 12, 10, 4]

        for index, count in enumerate(sample_counts):
            date = today - timedelta(days=6 - index)

            OccupancyHistory.objects.get_or_create(
                date=date,
                defaults={"occupied_count": count}
            )

        OccupancyHistory.objects.get_or_create(
            date=today,
            defaults={
                "occupied_count": Pallet.objects.count()
            }
        )

    def seed_users(self):
        roles = ["admin", "auditor", "technician"]

        for role in roles:
            # Create the role group if it does not already exist.
            group, _ = Group.objects.get_or_create(name=role)

            # Read credentials from environment variables.
            prefix = f"EVAL_{role.upper()}"
            username = os.environ.get(f"{prefix}_USERNAME")
            password = os.environ.get(f"{prefix}_PASSWORD")

            # Allow warehouse-only seeding when no credentials are supplied.
            if not username and not password:
                self.stdout.write(
                    self.style.WARNING(
                        f"Skipping {role} account: credentials not provided."
                    )
                )
                continue

            if not username or not password:
                raise CommandError(
                    f"Both {prefix}_USERNAME and {prefix}_PASSWORD are required."
                )

            user, created = User.objects.get_or_create(
                username=username
            )

            # Hash the password and revoke old tokens if credentials change.
            if created or not user.check_password(password):
                user.set_password(password)
                Token.objects.filter(user=user).delete()

            user.is_active = True
            user.save()

            # Assign exactly one application role.
            user.groups.set([group])

            self.stdout.write(
                self.style.SUCCESS(f"Configured {role} demo account.")
            )