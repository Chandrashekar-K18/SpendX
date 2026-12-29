from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


def backfill_currency_inr(apps, schema_editor):
    Expense = apps.get_model("tracker", "Expense")
    MonthlyBudget = apps.get_model("tracker", "MonthlyBudget")
    Expense.objects.all().update(currency="INR")
    MonthlyBudget.objects.all().update(currency="INR")


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("tracker", "0002_monthlybudget"),
    ]

    operations = [
        migrations.AddField(
            model_name="expense",
            name="currency",
            field=models.CharField(choices=[("INR", "Indian Rupee (INR)"), ("USD", "US Dollar (USD)"), ("EUR", "Euro (EUR)")], default="INR", max_length=3),
        ),
        migrations.AddField(
            model_name="monthlybudget",
            name="currency",
            field=models.CharField(choices=[("INR", "Indian Rupee (INR)"), ("USD", "US Dollar (USD)"), ("EUR", "Euro (EUR)")], default="INR", max_length=3),
        ),
        migrations.RunPython(backfill_currency_inr, migrations.RunPython.noop),
        migrations.RemoveConstraint(model_name="monthlybudget", name="unique_monthly_budget_per_user"),
        migrations.AddConstraint(
            model_name="monthlybudget",
            constraint=models.UniqueConstraint(fields=("user", "month", "currency"), name="unique_monthly_budget_per_user_month_currency"),
        ),
        migrations.CreateModel(
            name="UserPreference",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("default_currency", models.CharField(choices=[("INR", "Indian Rupee (INR)"), ("USD", "US Dollar (USD)"), ("EUR", "Euro (EUR)")], default="INR", max_length=3)),
                ("user", models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name="spendx_preferences", to=settings.AUTH_USER_MODEL)),
            ],
        ),
    ]
