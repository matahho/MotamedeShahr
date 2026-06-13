from django.contrib import admin
from django.db.models import Count
from django.utils.html import format_html

from questionnaires.models import Questionnaire


@admin.register(Questionnaire)
class QuestionnaireAdmin(admin.ModelAdmin):
    list_display = ['name', 'category', 'questions_count', 'tree_builder_link', 'product_matcher_link', 'modified']
    list_filter = ['category']
    search_fields = ['name', 'category__name', 'category__slug']
    ordering = ['category']

    def get_urls(self):
        from django.urls import path
        from products.views.leaf_product_canvas import LeafProductCanvasView
        from questionnaires.views.tree_builder import QuestionnaireTreeBuilderView

        return [
            path(
                '<int:questionnaire_id>/tree-builder/',
                self.admin_site.admin_view(QuestionnaireTreeBuilderView.as_view()),
                name='questionnaire_tree_builder',
            ),
            path(
                '<int:questionnaire_id>/product-matcher/',
                self.admin_site.admin_view(LeafProductCanvasView.as_view()),
                name='questionnaire_product_matcher',
            ),
        ] + super().get_urls()

    def tree_builder_link(self, obj):
        from django.urls import reverse

        url = reverse('admin:questionnaire_tree_builder', kwargs={'questionnaire_id': obj.pk})
        return format_html(
            '<a href="{}" style="background:#6366f1;color:#fff;padding:3px 11px;border-radius:6px;'
            'text-decoration:none;font-size:12px;font-weight:600;white-space:nowrap">🌳 Tree Builder</a>',
            url,
        )

    tree_builder_link.short_description = ''

    def product_matcher_link(self, obj):
        from django.urls import reverse

        url = reverse('admin:questionnaire_product_matcher', kwargs={'questionnaire_id': obj.pk})
        return format_html(
            '<a href="{}" style="background:#10b981;color:#fff;padding:3px 11px;border-radius:6px;'
            'text-decoration:none;font-size:12px;font-weight:600;white-space:nowrap">🛒 Product Matcher</a>',
            url,
        )

    product_matcher_link.short_description = ''

    def questions_count(self, obj):
        count = obj.questions_count_annotation
        return format_html(
            '<span style="font-weight:600">{}</span> question{}',
            count,
            's' if count != 1 else '',
        )

    questions_count.short_description = 'Questions'
    questions_count.admin_order_field = 'questions_count_annotation'

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(questions_count_annotation=Count('questions'))
