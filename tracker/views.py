from datetime import date
from decimal import Decimal

from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Sum
from django.shortcuts import render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.generic import CreateView
from rest_framework import status, viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import Category, Expense
from .serializers import CategorySerializer, ExpenseSerializer


class RegisterView(CreateView):
    # Django's built-in form supplies username/password validation and hashing.
    form_class = UserCreationForm
    template_name = "registration/register.html"
    success_url = reverse_lazy("login")


class CategoryViewSet(viewsets.ModelViewSet):
    serializer_class = CategorySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        # Every query is scoped to the logged-in user to prevent cross-account
        # access.
        return Category.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def destroy(self, request, *args, **kwargs):
        category = self.get_object()
        # The model uses PROTECT, but this explicit check produces a useful API
        # message instead of exposing a database-level error.
        if category.expenses.exists():
            return Response(
                {"detail": "Delete or reassign this category's expenses first."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return super().destroy(request, *args, **kwargs)


class ExpenseViewSet(viewsets.ModelViewSet):
    serializer_class = ExpenseSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        # select_related avoids one database query per expense when category
        # details are serialized.
        queryset = Expense.objects.filter(user=self.request.user).select_related("category")
        category_id = self.request.query_params.get("category")
        month = self.request.query_params.get("month")

        if category_id:
            # Query parameters are strings; validate and convert them before
            # applying filters.
            try:
                category_id = int(category_id)
            except ValueError:
                raise ValidationError({"category": "Use a valid category ID."})
            queryset = queryset.filter(category_id=category_id)

        if month:
            # date.fromisoformat validates the YYYY-MM value after appending the
            # first day of the month.
            try:
                parsed_month = date.fromisoformat(f"{month}-01")
            except ValueError:
                raise ValidationError({"month": "Use YYYY-MM format."})
            queryset = queryset.filter(date__year=parsed_month.year, date__month=parsed_month.month)

        return queryset

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


def dashboard(request):
    # localdate respects the TIME_ZONE setting while calculating the current
    # month.
    today = timezone.localdate()
    expenses = Expense.objects.filter(user=request.user)
    month_total = expenses.filter(date__year=today.year, date__month=today.month).aggregate(
        total=Sum("amount")
    )["total"] or Decimal("0.00")
    total = expenses.aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
    recent_expenses = expenses.select_related("category")[:5]
    return render(
        request,
        "tracker/dashboard.html",
        {"total": total, "month_total": month_total, "recent_expenses": recent_expenses},
    )


def expenses_page(request):
    # Render category choices server-side; the expense table itself is loaded
    # by JavaScript through the API.
    categories = Category.objects.filter(user=request.user)
    return render(request, "tracker/expenses.html", {"categories": categories})


def categories_page(request):
    return render(request, "tracker/categories.html")
