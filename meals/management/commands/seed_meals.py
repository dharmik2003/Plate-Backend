import json
import os
from datetime import datetime

from django.conf import settings
from django.core.management.base import BaseCommand
from meals.models import Meal


class Command(BaseCommand):
    help = "Load seed_meals.json into the database (idempotent)."

    def handle(self, *args, **options):
        if Meal.objects.exists():
            self.stdout.write(self.style.WARNING(
                "Meals already exist in the database — skipping seed to avoid duplicates."
            ))
            return

        seed_path = os.path.join(settings.BASE_DIR, "seed_meals.json")

        if not os.path.exists(seed_path):
            self.stdout.write(self.style.ERROR(f"seed_meals.json not found at {seed_path}"))
            return

        with open(seed_path, "r") as f:
            data = json.load(f)

        meals_to_create = []
        for entry in data:
            eaten_at = datetime.strptime(entry["eaten_at"], "%Y-%m-%dT%H:%M:%SZ")
            meals_to_create.append(Meal(
                name=entry["name"],
                calories=entry["calories"],
                protein_g=entry["protein_g"],
                carbs_g=entry["carbs_g"],
                fat_g=entry["fat_g"],
                tags=entry["tags"],
                eaten_at=eaten_at,
                source="manual",
            ))

        Meal.objects.bulk_create(meals_to_create)
        self.stdout.write(self.style.SUCCESS(f"Seeded {len(meals_to_create)} meals."))