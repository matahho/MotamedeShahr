from django.contrib import admin
from django.db.models import Count
from django.utils.html import format_html

from questionnaires.models import (
    Answer,
    Question,
    QuestionnaireSession,
    QuestionOption,
    Questionnaire,
)

# ── Inlines ───────────────────────────────────────────────────────────────────


class QuestionOptionInline(admin.TabularInline):
    model = QuestionOption
    extra = 3
    fields = ['value', 'order', 'product_filter', 'link', 'description', 'image']
    ordering = ['order']


class QuestionInline(admin.StackedInline):
    model = Question
    extra = 1
    fields = ['text', 'question_type', 'order', 'is_required']
    ordering = ['order']
    show_change_link = True  # "Change" link → Question detail page to add options


class AnswerInline(admin.TabularInline):
    model = Answer
    extra = 0
    readonly_fields = ['question', 'selected_options_display']
    fields = ['question', 'selected_options_display']
    can_delete = False

    def selected_options_display(self, obj):
        options = obj.selected_options.all()
        if not options:
            return '—'
        return format_html(
            '<ul style="margin:0;padding-left:16px">{}</ul>',
            format_html(''.join(f'<li>{opt.value}</li>' for opt in options)),
        )

    selected_options_display.short_description = 'Selected options'


# ── Questionnaire ─────────────────────────────────────────────────────────────


@admin.register(Questionnaire)
class QuestionnaireAdmin(admin.ModelAdmin):
    list_display = ['name', 'category', 'version', 'questions_count', 'created']
    list_filter = ['category']
    search_fields = ['name', 'category__name', 'category__slug']
    ordering = ['category', '-version']
    inlines = [QuestionInline]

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


# ── Question ──────────────────────────────────────────────────────────────────


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = [
        'questionnaire',
        'short_text',
        'question_type',
        'order',
        'is_required',
        'options_count',
    ]
    list_filter = [
        'questionnaire__category',
        'questionnaire',
        'question_type',
        'is_required',
    ]
    search_fields = ['text', 'questionnaire__name', 'questionnaire__category__name']
    ordering = ['questionnaire', 'order']
    inlines = [QuestionOptionInline]

    fieldsets = [
        (
            None,
            {
                'fields': [
                    'questionnaire',
                    'text',
                    'question_type',
                    'order',
                    'is_required',
                    'link',
                    'description',
                    'image',
                ]
            },
        ),
    ]

    def short_text(self, obj):
        return obj.text[:80] + '…' if len(obj.text) > 80 else obj.text

    short_text.short_description = 'Question'
    short_text.admin_order_field = 'text'

    def options_count(self, obj):
        count = obj.options_count_annotation
        color = '#d32f2f' if count == 0 else '#388e3c'
        return format_html('<span style="color:{};font-weight:600">{}</span>', color, count)

    options_count.short_description = 'Options'
    options_count.admin_order_field = 'options_count_annotation'

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .select_related('questionnaire')
            .annotate(options_count_annotation=Count('options'))
        )


# ── QuestionnaireSession ──────────────────────────────────────────────────────


@admin.register(QuestionnaireSession)
class QuestionnaireSessionAdmin(admin.ModelAdmin):
    list_display = [
        'uuid_short',
        'questionnaire',
        'user',
        'status_badge',
        'started_at',
        'completed_at',
    ]
    list_filter = ['status', 'questionnaire__category', 'questionnaire']
    search_fields = ['uuid', 'user__email', 'questionnaire__name']
    ordering = ['-started_at']
    readonly_fields = [
        'uuid',
        'questionnaire',
        'user',
        'status',
        'started_at',
        'completed_at',
    ]
    inlines = [AnswerInline]

    def uuid_short(self, obj):
        return str(obj.uuid)[:8] + '…'

    uuid_short.short_description = 'UUID'
    uuid_short.admin_order_field = 'uuid'

    def status_badge(self, obj):
        colours = {
            'In Progress': ('#1565c0', '#e3f2fd'),
            'Completed': ('#2e7d32', '#e8f5e9'),
            'Abandoned': ('#b71c1c', '#ffebee'),
        }
        fg, bg = colours.get(obj.status, ('#424242', '#f5f5f5'))
        return format_html(
            '<span style="background:{};color:{};padding:2px 10px;border-radius:'
            '12px;font-size:12px;font-weight:600">{}</span>',
            bg,
            fg,
            obj.status,
        )

    status_badge.short_description = 'Status'
    status_badge.admin_order_field = 'status'

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
