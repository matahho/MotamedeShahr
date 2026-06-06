from django.contrib import admin
from django.utils.html import format_html

from products.models import ProductSuggestion
from products.models.suggestion import SuggestionType


@admin.register(ProductSuggestion)
class ProductSuggestionAdmin(admin.ModelAdmin):
    list_display = ['product', 'suggestion_type_badge', 'notes_preview', 'created']
    list_filter = ['suggestion_type', 'product__category']
    search_fields = ['product__title', 'notes']
    autocomplete_fields = ['product']
    ordering = ['suggestion_type', 'product__title']

    def suggestion_type_badge(self, obj):
        if obj.suggestion_type == SuggestionType.GREEN:
            color, label = '#388e3c', '✓ Buy Today'
        else:
            color, label = '#d32f2f', '✗ Avoid'
        return format_html(
            '<span style="background:{};color:#fff;border-radius:12px;'
            'padding:2px 10px;font-size:12px;font-weight:600">{}</span>',
            color,
            label,
        )

    suggestion_type_badge.short_description = 'Type'

    def notes_preview(self, obj):
        if not obj.notes:
            return format_html('<span style="color:#9ca3af">—</span>')
        truncated = obj.notes[:60] + ('…' if len(obj.notes) > 60 else '')
        return truncated

    notes_preview.short_description = 'Notes'
