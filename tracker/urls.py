from django.contrib.auth.decorators import login_required
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (CategoryViewSet, ExpenseViewSet, MonthlyBudgetViewSet, account_settings,
                    categories_page, dashboard, expenses_page, export_expenses, export_expenses_xlsx)

router = DefaultRouter()
# DRF generates list, detail, create, update, and delete routes for each
# registered viewset.
router.register("categories", CategoryViewSet, basename="category")
router.register("expenses", ExpenseViewSet, basename="expense")
router.register("budgets", MonthlyBudgetViewSet, basename="budget")

urlpatterns = [
    # login_required protects browser pages, while API viewsets enforce
    # authentication through REST_FRAMEWORK permissions.
    path("", login_required(dashboard), name="dashboard"),
    path("expenses/", login_required(expenses_page), name="expenses"),
    path("categories/", login_required(categories_page), name="categories"),
    path("expenses/export.csv", login_required(export_expenses), name="export_expenses"),
    path("expenses/export.xlsx", login_required(export_expenses_xlsx), name="export_expenses_xlsx"),
    path("account/", login_required(account_settings), name="account_settings"),
    path("api/", include(router.urls)),
]
