from rest_framework import serializers

from .models import CURRENCY_CHOICES, Category, Expense, MonthlyBudget


class CategorySerializer(serializers.ModelSerializer):
    expenses_count = serializers.IntegerField(source="expenses.count", read_only=True)
    class Meta:
        model = Category
        fields = ["id", "name", "expenses_count"]

    def validate_name(self, value):
        # DRF calls this validator for create and update requests. Exclude the
        # current instance during updates so saving an unchanged name is valid.
        request = self.context.get("request")
        if request and Category.objects.filter(user=request.user, name=value).exclude(
            pk=getattr(self.instance, "pk", None)
        ).exists():
            raise serializers.ValidationError("You already have a category with this name.")
        return value


class ExpenseSerializer(serializers.ModelSerializer):
    # Expose the related category name for display without accepting it as an
    # writable field from the client.
    category_name = serializers.CharField(source="category.name", read_only=True)
    currency = serializers.ChoiceField(choices=CURRENCY_CHOICES, required=False)

    class Meta:
        model = Expense
        fields = ["id", "title", "amount", "currency", "category", "category_name", "date", "note"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            # Limit category choices to the authenticated user's categories.
            self.fields["category"].queryset = Category.objects.filter(user=request.user)


class MonthlyBudgetSerializer(serializers.ModelSerializer):
    currency = serializers.ChoiceField(choices=CURRENCY_CHOICES, required=False)
    class Meta:
        model = MonthlyBudget
        fields = ["id", "month", "amount", "currency"]

    def validate_month(self, value):
        if value.day != 1:
            raise serializers.ValidationError("Choose the first day of the month.")
        return value

    def validate(self, attrs):
        request = self.context.get("request")
        fallback_currency = getattr(getattr(request.user, "spendx_preferences", None), "default_currency", "INR") if request else "INR"
        month = attrs.get("month", getattr(self.instance, "month", None))
        currency = attrs.get("currency", getattr(self.instance, "currency", fallback_currency))
        if request and month and MonthlyBudget.objects.filter(user=request.user, month=month, currency=currency).exclude(
            pk=getattr(self.instance, "pk", None)
        ).exists():
            raise serializers.ValidationError("A budget already exists for this month and currency.")
        return attrs

