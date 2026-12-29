from datetime import date
import csv
from decimal import Decimal

from django.contrib.auth import logout
from django.contrib.auth.forms import UserCreationForm
from django import forms
from django.db import models
from django.db.models import Sum
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.generic import CreateView
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import CURRENCY_CHOICES, Category, Expense, MonthlyBudget, UserPreference
from .serializers import CategorySerializer, ExpenseSerializer, MonthlyBudgetSerializer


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

    def perform_update(self, serializer):
        serializer.save(user=self.request.user)

    @action(detail=True, methods=["post"])
    def reassign_and_delete(self, request, pk=None):
        category = self.get_object()
        try:
            target_id = int(request.data.get("target_category"))
        except (TypeError, ValueError):
            raise ValidationError({"target_category": "Choose a valid category."})
        target = Category.objects.filter(user=request.user).exclude(pk=category.pk).filter(pk=target_id).first()
        if not target:
            raise ValidationError({"target_category": "Choose one of your other categories."})
        Expense.objects.filter(user=request.user, category=category).update(category=target)
        category.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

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
        currency = self.request.query_params.get("currency")
        month = self.request.query_params.get("month")
        start_date = self.request.query_params.get("start_date")
        end_date = self.request.query_params.get("end_date")
        search = self.request.query_params.get("search", "").strip()
        ordering = self.request.query_params.get("ordering", "-date")

        if category_id:
            # Query parameters are strings; validate and convert them before
            # applying filters.
            try:
                category_id = int(category_id)
            except ValueError:
                raise ValidationError({"category": "Use a valid category ID."})
            queryset = queryset.filter(category_id=category_id)

        if currency:
            if currency not in dict(CURRENCY_CHOICES):
                raise ValidationError({"currency": "Use INR, USD, or EUR."})
            queryset = queryset.filter(currency=currency)

        if month:
            # date.fromisoformat validates the YYYY-MM value after appending the
            # first day of the month.
            try:
                parsed_month = date.fromisoformat(f"{month}-01")
            except ValueError:
                raise ValidationError({"month": "Use YYYY-MM format."})
            queryset = queryset.filter(date__year=parsed_month.year, date__month=parsed_month.month)

        if start_date:
            try:
                queryset = queryset.filter(date__gte=date.fromisoformat(start_date))
            except ValueError:
                raise ValidationError({"start_date": "Use YYYY-MM-DD format."})
        if end_date:
            try:
                queryset = queryset.filter(date__lte=date.fromisoformat(end_date))
            except ValueError:
                raise ValidationError({"end_date": "Use YYYY-MM-DD format."})
        if start_date and end_date and start_date > end_date:
            raise ValidationError({"date_range": "Start date must not be after end date."})
        if search:
            queryset = queryset.filter(models.Q(title__icontains=search) | models.Q(note__icontains=search))
        allowed_ordering = {"date", "-date", "amount", "-amount"}
        if ordering not in allowed_ordering:
            raise ValidationError({"ordering": "Use date, -date, amount, or -amount."})
        queryset = queryset.order_by(ordering, "-id")

        return queryset

    def perform_create(self, serializer):
        serializer.save(user=self.request.user, currency=serializer.validated_data.get("currency", get_default_currency(self.request.user)))


class MonthlyBudgetViewSet(viewsets.ModelViewSet):
    serializer_class = MonthlyBudgetSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return MonthlyBudget.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user, currency=serializer.validated_data.get("currency", get_default_currency(self.request.user)))

    def perform_update(self, serializer):
        serializer.save(user=self.request.user)


def dashboard(request):
    # localdate respects the TIME_ZONE setting while calculating the current
    # month.
    today = timezone.localdate()
    expenses = Expense.objects.filter(user=request.user)
    selected = request.GET.get("month", f"{today.year:04d}-{today.month:02d}")
    try:
        selected_date = date.fromisoformat(f"{selected}-01")
        selected = selected_date.strftime("%Y-%m")
    except ValueError:
        selected_date = today.replace(day=1)
        selected = selected_date.strftime("%Y-%m")
    period_expenses = expenses.filter(date__year=selected_date.year, date__month=selected_date.month)
    month_totals = list(period_expenses.values("currency").annotate(total=Sum("amount")).order_by("currency"))
    all_time_totals = list(expenses.values("currency").annotate(total=Sum("amount")).order_by("currency"))
    recent_expenses = expenses.select_related("category")[:5]
    category_totals = list(period_expenses.values("category__name", "currency").annotate(total=Sum("amount")).order_by("currency", "category__name"))
    spent_by_currency = {row["currency"]: row["total"] for row in month_totals}
    for row in category_totals:
        currency_total = spent_by_currency.get(row["currency"], Decimal("0.00"))
        row["share_percent"] = round(float(row["total"] / currency_total * 100)) if currency_total else 0
    monthly_trend = {code: [] for code, _ in CURRENCY_CHOICES}
    for offset in range(5, -1, -1):
        month_index = selected_date.year * 12 + selected_date.month - 1 - offset
        year, month_zero = divmod(month_index, 12)
        month_values = expenses.filter(date__year=year, date__month=month_zero + 1).values("currency").annotate(total=Sum("amount"))
        totals_by_code = {row["currency"]: row["total"] for row in month_values}
        for code, _ in CURRENCY_CHOICES:
            monthly_trend[code].append({"month": f"{year}-{month_zero + 1:02d}",
                                        "label": date(year, month_zero + 1, 1).strftime("%b"),
                                        "total": totals_by_code.get(code, Decimal("0.00"))})
    for rows in monthly_trend.values():
        peak = max((row["total"] for row in rows), default=Decimal("0.00"))
        for row in rows:
            row["height"] = round(float(row["total"] / peak * 100)) if peak else 0
    budgets = list(MonthlyBudget.objects.filter(user=request.user, month=selected_date).order_by("currency"))
    budget_rows = [{"budget": item, "spent": spent_by_currency.get(item.currency, Decimal("0.00")),
                    "remaining": item.amount - spent_by_currency.get(item.currency, Decimal("0.00")),
                    "percent_used": round(float(spent_by_currency.get(item.currency, Decimal("0.00")) / item.amount * 100)),
                    "bar_percent": min(100, round(float(spent_by_currency.get(item.currency, Decimal("0.00")) / item.amount * 100))),
                    "status": "over" if item.amount < spent_by_currency.get(item.currency, Decimal("0.00")) else
                              "near" if spent_by_currency.get(item.currency, Decimal("0.00")) >= item.amount * Decimal("0.8") else "ok"}
                   for item in budgets]
    default_currency = get_default_currency(request.user)
    return render(
        request,
        "tracker/dashboard.html",
        {"month_totals": month_totals, "all_time_totals": all_time_totals, "recent_expenses": recent_expenses,
         "selected_month": selected, "category_totals": category_totals, "monthly_trend": monthly_trend,
         "budget_rows": budget_rows, "default_currency": default_currency},
    )


def expenses_page(request):
    # Render category choices server-side; the expense table itself is loaded
    # by JavaScript through the API.
    categories = Category.objects.filter(user=request.user)
    return render(request, "tracker/expenses.html", {"categories": categories, "default_currency": get_default_currency(request.user)})


def categories_page(request):
    return render(request, "tracker/categories.html")


def export_expenses(request):
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="spendx-expenses.csv"'
    writer = csv.writer(response)
    writer.writerow(["Title", "Amount", "Currency", "Date", "Category", "Note"])
    for expense in Expense.objects.filter(user=request.user).select_related("category").order_by("-date", "-id"):
        writer.writerow([expense.title, expense.amount, expense.currency, expense.date.isoformat(), expense.category.name, expense.note])
    return response


def export_expenses_xlsx(request):
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Expenses"
    headers = ["Title", "Amount", "Currency", "Date", "Category", "Note"]
    sheet.append(headers)
    for cell in sheet[1]:
        cell.font = Font(name="Aptos", size=11, bold=True, color="FFFFFF")
        cell.fill = PatternFill(fill_type="solid", fgColor="16765F")

    for expense in Expense.objects.filter(user=request.user).select_related("category").order_by("-date", "-id"):
        sheet.append([expense.title, float(expense.amount), expense.currency, expense.date, expense.category.name, expense.note])
        sheet.cell(sheet.max_row, 2).number_format = '#,##0.00'
        sheet.cell(sheet.max_row, 4).number_format = "dd-mmm-yyyy"

    for column, width in {1: 26, 2: 14, 3: 12, 4: 18, 5: 22, 6: 40}.items():
        sheet.column_dimensions[get_column_letter(column)].width = width
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = 'attachment; filename="spendx-expenses.xlsx"'
    workbook.save(response)
    return response


class AccountEmailForm(forms.Form):
    email = forms.EmailField(label="Password recovery email")
    default_currency = forms.ChoiceField(choices=CURRENCY_CHOICES, label="Default currency for new records")


def account_settings(request):
    if request.method == "POST":
        if request.POST.get("action") == "delete":
            user = request.user
            logout(request)
            user.delete()
            return redirect("login")
        form = AccountEmailForm(request.POST)
        if form.is_valid():
            request.user.email = form.cleaned_data["email"]
            request.user.save(update_fields=["email"])
            UserPreference.objects.update_or_create(user=request.user, defaults={"default_currency": form.cleaned_data["default_currency"]})
            return redirect("account_settings")
    else:
        form = AccountEmailForm(initial={"email": request.user.email, "default_currency": get_default_currency(request.user)})
    return render(request, "registration/account_settings.html", {"form": form})


def get_default_currency(user):
    try:
        return user.spendx_preferences.default_currency
    except UserPreference.DoesNotExist:
        return "INR"
