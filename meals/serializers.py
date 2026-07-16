import re
from datetime import timezone as dt_timezone

from django.utils import timezone
from rest_framework import serializers

from .models import Meal

ALLOWED_TAGS = {"vegetarian", "non-vegetarian", "vegan", "high-protein", "low-carb", "snack"}


def normalize_name(name: str) -> str:
    """Lowercase, trim, collapse internal whitespace."""
    return re.sub(r"\s+", " ", name.strip().lower())


class MealSerializer(serializers.ModelSerializer):
    class Meta:
        model = Meal
        fields = [
            "id", "name", "calories", "protein_g", "carbs_g",
            "fat_g", "tags", "eaten_at", "source",
        ]
        read_only_fields = ["id", "source"]

    def validate_calories(self, value):
        if not (1 <= value <= 5000):
            raise serializers.ValidationError("calories must be between 1 and 5000.")
        return value

    def validate_name(self, value):
        if len(value) > 100:
            raise serializers.ValidationError("name must be at most 100 characters.")
        if not value.strip():
            raise serializers.ValidationError("name cannot be empty.")
        return value

    def validate_tags(self, value):
        invalid = set(value) - ALLOWED_TAGS
        if invalid:
            raise serializers.ValidationError(
                f"invalid tags: {', '.join(sorted(invalid))}. "
                f"Allowed: {', '.join(sorted(ALLOWED_TAGS))}."
            )
        return value

    def validate_eaten_at(self, value):
        if value > timezone.now():
            raise serializers.ValidationError("eaten_at cannot be in the future.")
        return value