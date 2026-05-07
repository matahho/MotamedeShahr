from .views import CategorySelectionView
from django.urls import path

app_name = "products"

urlpatterns = [
    path('', CategorySelectionView.as_view(), name='category-selection'),
]