from django.contrib import admin

from products.models import ReviewCategory, OverallReview


class ReviewCategoryInline(admin.TabularInline):
    model = ReviewCategory
    extra = 0
    fields = ['name', 'sentiment', 'link']


@admin.register(ReviewCategory)
class ReviewCategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'product', 'sentiment', 'mention_count', 'link']
    list_filter = ['sentiment', 'product__category']
    search_fields = ['name', 'product__title']

    def mention_count(self, obj):
        return obj.reviews.count()

    mention_count.short_description = 'Mentions'


@admin.register(OverallReview)
class OverallReviewAdmin(admin.ModelAdmin):
    list_display = ['product', 'created', 'modified']
    search_fields = ['product__title', 'summary']
    readonly_fields = ['created', 'modified']
    fields = ['product', 'summary', 'created', 'modified']
