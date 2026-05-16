from django.contrib import admin
from django.db.models import Count
from django.utils.html import format_html

from products.models import Product, ProductImage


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


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = [
        'title', 'category', 'price', 'is_available',
        'images_count', 'tag_list_display', 'created',
    ]
    list_filter = ['category', 'is_available']
    list_editable = ['is_available']
    search_fields = ['title', 'description', 'category__name']
    ordering = ['category', 'title']
    inlines = [ProductImageInline]

    fieldsets = [
        (None, {
            'fields': ['category', 'title', 'description', 'price', 'is_available'],
        }),
        ('Discoverability', {
            'fields': ['tags', 'attributes'],
            'description': (
                '<b>tags</b>: display labels on cards, e.g. <code>["Wireless", "Premium"]</code><br>'
                '<b>attributes</b>: filterable specs matched against questionnaire answers, '
                'e.g. <code>{"connectivity": "wireless"}</code>'
            ),
        }),
    ]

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

    def primary_image_preview(self, obj):
        img = obj.primary_image
        if img:
            return format_html(
                '<img src="{}" style="height:50px;width:50px;object-fit:cover;border-radius:6px;" />',
                img.image.url,
            )
        return '—'
    primary_image_preview.short_description = 'Image'

    def get_queryset(self, request):
        return (
            super().get_queryset(request)
            .select_related('category')
            .annotate(images_count_annotation=Count('images'))
        )
