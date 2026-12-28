from rest_framework import serializers

from .models import Category, Expense


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name"]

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

    class Meta:
        model = Expense
        fields = ["id", "title", "amount", "category", "category_name", "date", "note"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            # Limit category choices to the authenticated user's categories.
            self.fields["category"].queryset = Category.objects.filter(user=request.user)

