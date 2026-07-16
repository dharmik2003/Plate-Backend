import datetime
from collections import Counter

from django.conf import settings
from django.db.models import Sum, Count, Q
from django.db.models.functions import TruncDate
from django.utils import timezone
from django.utils.dateparse import parse_date
from rest_framework import generics, status
from rest_framework.decorators import api_view
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response

from .models import Meal
from .serializers import MealSerializer, normalize_name


class MealPagination(PageNumberPagination):
    page_size = 10


class MealListCreateView(generics.ListCreateAPIView):
    serializer_class = MealSerializer
    pagination_class = MealPagination

    def get_queryset(self):
        qs = Meal.objects.all().order_by("-eaten_at")
        params = self.request.query_params

        date_str = params.get("date")
        if date_str:
            date_obj = parse_date(date_str)
            if date_obj:
                qs = qs.filter(eaten_at__date=date_obj)

        tag = params.get("tag")
        if tag:
            qs = qs.filter(tags__contains=[tag])

        search = params.get("search")
        if search:
            qs = qs.filter(Q(name__icontains=search))

        return qs

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        name = serializer.validated_data["name"]
        eaten_at = serializer.validated_data["eaten_at"]
        norm_name = normalize_name(name)

        window_start = eaten_at - __import__("datetime").timedelta(minutes=30)
        window_end = eaten_at + __import__("datetime").timedelta(minutes=30)

        existing = Meal.objects.filter(
            eaten_at__range=(window_start, window_end)
        )
        for meal in existing:
            if normalize_name(meal.name) == norm_name:
                return Response(
                    {"detail": "A meal with this name already exists within 30 minutes of this time."},
                    status=status.HTTP_409_CONFLICT,
                )

        self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)


class MealDeleteView(generics.DestroyAPIView):
    queryset = Meal.objects.all()
    serializer_class = MealSerializer


@api_view(["GET"])
def meal_summary(request):
    date_str = request.query_params.get("date")
    if date_str:
        target_date = parse_date(date_str)
        if not target_date:
            return Response({"date": "Invalid date format, expected YYYY-MM-DD."}, status=400)
    else:
        target_date = timezone.now().date()

    qs = Meal.objects.filter(eaten_at__date=target_date)

    agg = qs.aggregate(
        total_calories=Sum("calories"),
        total_protein=Sum("protein_g"),
        total_carbs=Sum("carbs_g"),
        total_fat=Sum("fat_g"),
        meal_count=Count("id"),
    )

    total_calories = agg["total_calories"] or 0
    goal = settings.DAILY_GOAL_KCAL

    tag_counter = Counter()
    for tags in qs.values_list("tags", flat=True):
        tag_counter.update(tags)
    top_tags = [tag for tag, _ in tag_counter.most_common(3)]

    return Response({
        "date": str(target_date),
        "total_calories": total_calories,
        "goal_kcal": goal,
        "remaining_kcal": goal - total_calories,
        "macros": {
            "protein_g": agg["total_protein"] or 0,
            "carbs_g": agg["total_carbs"] or 0,
            "fat_g": agg["total_fat"] or 0,
        },
        "meal_count": agg["meal_count"] or 0,
        "top_tags": top_tags,
    })


@api_view(["GET"])
def meal_trends(request):
    days_str = request.query_params.get("days", "7")
    try:
        days = int(days_str)
    except ValueError:
        return Response({"days": "Must be an integer."}, status=400)

    if days < 1 or days > 30:
        return Response({"days": "Must be between 1 and 30."}, status=400)

    today = timezone.now().date()
    start_date = today - datetime.timedelta(days=days - 1)

    # Query 1: aggregate meals grouped by day, in the range
    rows = (
        Meal.objects
        .filter(eaten_at__date__gte=start_date, eaten_at__date__lte=today)
        .annotate(day=TruncDate("eaten_at"))
        .values("day")
        .annotate(calories=Sum("calories"), meal_count=Count("id"))
    )
    by_day = {row["day"]: row for row in rows}

    # Gap-fill in Python — no extra DB queries
    series = []
    for i in range(days):
        d = start_date + datetime.timedelta(days=i)
        row = by_day.get(d)
        series.append({
            "date": str(d),
            "calories": row["calories"] if row else 0,
            "meal_count": row["meal_count"] if row else 0,
        })

    total_calories = sum(day["calories"] for day in series)
    avg_daily_kcal = total_calories // days if days else 0

    best_day = max(series, key=lambda d: d["calories"]) if series else None
    goal = settings.DAILY_GOAL_KCAL
    days_over_goal = sum(1 for day in series if day["calories"] > goal)

    return Response({
        "days": days,
        "series": series,
        "avg_daily_kcal": avg_daily_kcal,
        "best_day": {"date": best_day["date"], "calories": best_day["calories"]} if best_day else None,
        "days_over_goal": days_over_goal,
    })
