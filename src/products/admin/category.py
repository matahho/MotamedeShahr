from django.contrib import admin
from django.utils.html import format_html
from products.models import Category


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'image_preview']
    readonly_fields = ['image_preview']

    def image_preview(self, obj):
        if obj.icon:
            return format_html('<img src="{}" width="50" height="50" />', obj.icon.url)
        return 'No icon'
    image_preview.short_description = 'Icon'