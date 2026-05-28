from django.contrib import admin

from products.models import Review


class ReviewInline(admin.StackedInline):
    model = Review
    extra = 0
    readonly_fields = ['user', 'rating', 'description', 'created']
    fields = ['user', 'rating', 'description', 'created']
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ['product', 'user', 'rating', 'created']
    list_filter = ['rating']
    search_fields = ['product__title', 'user__username']
    readonly_fields = ['product', 'user', 'rating', 'description', 'created']
    ordering = ['-created']
