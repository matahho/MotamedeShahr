from django.contrib import admin
from django.utils.html import format_html

from products.models import Category


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug', 'image_preview']
    readonly_fields = ['image_preview']
    search_fields = ['name', 'slug']

    fieldsets = [
        (None, {'fields': ['name', 'slug', 'icon', 'image_preview']}),
    ]

    def image_preview(self, obj):
        if obj.icon:
            return format_html(
                '<img src="{}" style="height:50px;width:50px;object-fit:contain;border-radius:8px;" />',
                obj.icon.url,
            )
        return format_html('<span style="color:#9ca3af">No icon</span>')

    image_preview.short_description = 'Icon preview'
