from django.conf import settings
from django.db import models
from django.core.validators import MinValueValidator
from decimal import Decimal


CURRENCY_CHOICES = [("INR", "Indian Rupee (INR)"), ("USD", "US Dollar (USD)"), ("EUR", "Euro (EUR)")]


class Category(models.Model):
    # Categories belong to one account so two users can reuse the same name.
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="categories",
    )
    name = models.CharField(max_length=100)

    class Meta:
        ordering = ["name"]
        # This database constraint prevents duplicate names for the same user,
        # even if validation is bypassed by another code path.
        constraints = [
            models.UniqueConstraint(fields=["user", "name"], name="unique_category_per_user")
        ]

    def __str__(self):
        return self.name


class Expense(models.Model):
    # Expenses are private to their owner and are removed when that user is
    # deleted.
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="expenses",
    )
    category = models.ForeignKey(
        Category,
        # PROTECT keeps a category from being deleted while expenses still refer
        # to it; the API gives a clearer error before attempting deletion.
        on_delete=models.PROTECT,
        related_name="expenses",
    )
    title = models.CharField(max_length=200)
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        # Decimal validation avoids floating-point rounding errors in money
        # calculations.
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    currency = models.CharField(max_length=3, choices=CURRENCY_CHOICES, default="INR")
    date = models.DateField()
    note = models.TextField(blank=True)

    class Meta:
        ordering = ["-date", "-id"]

    def __str__(self):
        return f"{self.title} - {self.amount} {self.currency}"


class MonthlyBudget(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="monthly_budgets")
    month = models.DateField(help_text="First day of the budget month")
    amount = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))])
    currency = models.CharField(max_length=3, choices=CURRENCY_CHOICES, default="INR")

    class Meta:
        ordering = ["-month"]
        constraints = [models.UniqueConstraint(fields=["user", "month", "currency"], name="unique_monthly_budget_per_user_month_currency")]

    def __str__(self):
        return f"{self.user} - {self.month:%Y-%m}: {self.amount} {self.currency}"


class UserPreference(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="spendx_preferences")
    default_currency = models.CharField(max_length=3, choices=CURRENCY_CHOICES, default="INR")
