from django.contrib import admin
from django.utils.html import format_html

from products.models import Review
from products.models.review import ReviewStatus


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ['product', 'user', 'rating_stars', 'status_badge', 'status', 'created']
    list_filter = ['status', 'product__category', 'rating']
    search_fields = ['product__title', 'user__username', 'description']
    list_editable = ['status']
    ordering = ['-created']
    readonly_fields = ['product', 'user', 'rating', 'description', 'created', 'modified']
    filter_horizontal = ['tags']

    fieldsets = [
        (None, {'fields': ['product', 'user', 'rating', 'description']}),
        ('Moderation', {'fields': ['status', 'tags']}),
        ('Timestamps', {'fields': ['created', 'modified']}),
    ]

    def rating_stars(self, obj):
        filled = '★' * obj.rating
        empty = '☆' * (5 - obj.rating)
        return format_html(
            '<span style="color:#f59e0b;font-size:14px">{}</span>'
            '<span style="color:#d1d5db;font-size:14px">{}</span>',
            filled,
            empty,
        )

    rating_stars.short_description = 'Rating'

    def status_badge(self, obj):
        colors = {
            ReviewStatus.PENDING: ('#b45309', '#fef3c7', 'Pending'),
            ReviewStatus.APPROVED: ('#166534', '#dcfce7', 'Approved'),
            ReviewStatus.DISAPPROVED: ('#991b1b', '#fee2e2', 'Disapproved'),
        }
        text_color, bg_color, label = colors.get(obj.status, ('#6b7280', '#f3f4f6', obj.status))
        return format_html(
            '<span style="background:{};color:{};border-radius:10px;'
            'padding:2px 10px;font-size:12px;font-weight:600">{}</span>',
            bg_color,
            text_color,
            label,
        )

    status_badge.short_description = 'Status'
