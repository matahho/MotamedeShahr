from django.shortcuts import render, get_object_or_404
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

    def post(self, request):
        category_uuid = request.POST.get('category_uuid')
        print(category_uuid)
