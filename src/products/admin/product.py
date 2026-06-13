from django.contrib import admin
from django.db.models import Count
from django.utils.html import format_html

from products.models import (
    Product,
    ProductImage,
    ReviewCategory,
    OverallReview,
    TechnicalReview,
    TechnicalReviewReference,
)


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1
    fields = ['image', 'alt_text', 'order', 'is_primary', 'preview']
    readonly_fields = ['preview']
    ordering = ['order']

    def preview(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" style="height:60px;width:60px;object-fit:cover;border-radius:8px;" />',
                obj.image.url,
            )
        return '—'

    preview.short_description = 'Preview'


class ReviewCategoryInline(admin.TabularInline):
    model = ReviewCategory
    extra = 0
    fields = ['name', 'sentiment', 'link']


class OverallReviewInline(admin.StackedInline):
    model = OverallReview
    extra = 0
    fields = ['summary']
    max_num = 1


class TechnicalReviewReferenceInline(admin.TabularInline):
    model = TechnicalReviewReference
    extra = 1
    fields = ['name', 'url']


class TechnicalReviewInline(admin.StackedInline):
    model = TechnicalReview
    extra = 0
    fields = ['rate', 'description']
    max_num = 1


@admin.register(TechnicalReview)
class TechnicalReviewAdmin(admin.ModelAdmin):
    list_display = ['product', 'rate']
    fields = ['product', 'rate', 'description']
    inlines = [TechnicalReviewReferenceInline]


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = [
        'title',
        'category',
        'price',
        'is_available',
        'recommendation_tag',
        'images_count',
        'tag_list_display',
        'created',
    ]
    list_filter = ['category', 'is_available', 'recommendation_tag']
    list_editable = ['is_available']
    search_fields = ['title', 'description', 'category__name']
    ordering = ['category', 'title']
    inlines = [ProductImageInline, ReviewCategoryInline, OverallReviewInline, TechnicalReviewInline]

    fieldsets = [
        (
            None,
            {
                'fields': [
                    'category',
                    'title',
                    'description',
                    'price',
                    'is_available',
                    'recommendation_tag',
                ],
            },
        ),
        (
            'Discoverability',
            {
                'fields': ['tags'],
                'description': (
                    '<b>tags</b>: display labels shown on product cards, ' 'e.g. <code>["Wireless", "Premium"]</code>'
                ),
            },
        ),
    ]

    # ── list column helpers ───────────────────────────────────────

    def images_count(self, obj):
        count = obj.images_count_annotation
        color = '#d32f2f' if count == 0 else '#388e3c'
        return format_html('<span style="color:{};font-weight:600">{}</span>', color, count)

    images_count.short_description = 'Images'
    images_count.admin_order_field = 'images_count_annotation'

    def tag_list_display(self, obj):
        tags = obj.tags or []
        if not tags:
            return format_html('<span style="color:#9ca3af">—</span>')
        pills = ''.join(
            f'<span style="background:#eef1fc;color:#1a3bc1;border-radius:12px;'
            f'padding:1px 8px;font-size:11px;margin-right:4px">{t}</span>'
            for t in tags[:4]
        )
        return format_html(pills)

    tag_list_display.short_description = 'Tags'

    def get_queryset(self, request):
        return (
            super().get_queryset(request).select_related('category').annotate(images_count_annotation=Count('images'))
        )
