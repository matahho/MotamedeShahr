from django.shortcuts import render
from django.views import View
from django.db.models import Count
from products.models import Category


class CategorySelectionView(View):

    def get(self, request):
        categories = Category.objects.all()

        context = {
            'categories': categories,
        }
        return render(request, 'shop/homepage.html', context)