from django.contrib.auth.decorators import login_required
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import CategoryViewSet, ExpenseViewSet, categories_page, dashboard, expenses_page

router = DefaultRouter()
# DRF generates list, detail, create, update, and delete routes for each
# registered viewset.
router.register("categories", CategoryViewSet, basename="category")
router.register("expenses", ExpenseViewSet, basename="expense")

urlpatterns = [
    # login_required protects browser pages, while API viewsets enforce
    # authentication through REST_FRAMEWORK permissions.
    path("", login_required(dashboard), name="dashboard"),
    path("expenses/", login_required(expenses_page), name="expenses"),
    path("categories/", login_required(categories_page), name="categories"),
    path("api/", include(router.urls)),
]
