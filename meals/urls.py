from django.urls import path
from . import views

urlpatterns = [
    path("meals/", views.MealListCreateView.as_view(), name="meal-list-create"),
    path("meals/<int:pk>/", views.MealDeleteView.as_view(), name="meal-delete"),
    path("meals/summary/", views.meal_summary, name="meal-summary"),
    path("meals/trends/", views.meal_trends, name="meal-trends"),
]