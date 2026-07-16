from django.contrib.postgres.fields import ArrayField
from django.db import models


class Meal(models.Model):
    name = models.CharField(max_length=100)
    calories = models.PositiveIntegerField()
    protein_g = models.FloatField()
    carbs_g = models.FloatField()
    fat_g = models.FloatField()
    tags = ArrayField(models.CharField(max_length=30), default=list, blank=True)
    eaten_at = models.DateTimeField()
    source = models.CharField(max_length=10, default="manual")  # "manual" or "ai" (bonus)

    class Meta:
        indexes = [
            models.Index(fields=["eaten_at"], name="idx_meal_eaten_at"),
            models.Index(fields=["tags"], name="idx_meal_tags"),
        ]

    def __str__(self):
        return f"{self.name} ({self.calories} kcal)"