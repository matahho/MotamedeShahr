from django.contrib import admin

from products.models.price_history import PriceHistory


class PriceHistoryInline(admin.TabularInline):
    model = PriceHistory
    extra = 0
    fields = ['price', 'recorded_at']
    ordering = ['-recorded_at']
    readonly_fields = ['recorded_at']


@admin.register(PriceHistory)
class PriceHistoryAdmin(admin.ModelAdmin):
    list_display = ['product', 'price', 'recorded_at']
    list_filter = ['product__category', 'recorded_at']
    search_fields = ['product__title']
    ordering = ['-recorded_at']
    readonly_fields = ['recorded_at']
    date_hierarchy = 'recorded_at'
