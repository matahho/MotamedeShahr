from django.contrib import admin

from products.models import Product, PriceHistory, SpecialDealPriceHistory


class ProductPriceProxy(Product):
    class Meta:
        proxy = True
        verbose_name = 'Product Price'
        verbose_name_plural = 'Product Prices'


class PriceHistoryReadOnlyInline(admin.TabularInline):
    model = PriceHistory
    extra = 0
    fields = ['price', 'recorded_at']
    readonly_fields = ['price', 'recorded_at']
    can_delete = False
    ordering = ['-recorded_at']
    verbose_name_plural = 'Price History (read-only)'


class SpecialDealInline(admin.TabularInline):
    model = SpecialDealPriceHistory
    extra = 1
    fields = ['name', 'url', 'price', 'deal_date']
    ordering = ['-deal_date']
    verbose_name_plural = 'Special Deals'


@admin.register(ProductPriceProxy)
class ProductPriceAdmin(admin.ModelAdmin):
    list_display = ['title', 'category', 'price']
    list_filter = ['category']
    search_fields = ['title']
    ordering = ['category', 'title']
    readonly_fields = ['title', 'category', 'price']
    fields = ['title', 'category', 'price', 'fire_price_buy', 'fire_price_avoid']
    inlines = [PriceHistoryReadOnlyInline, SpecialDealInline]
