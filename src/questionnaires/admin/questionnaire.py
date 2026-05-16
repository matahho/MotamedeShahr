from django.contrib import admin

from questionnaires.models import Questionnaire, Question


@admin.register(Questionnaire)
class QuestionnaireAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'version')
    list_filter = ('category',)
    search_fields = ('name','category__name', 'category__slug')


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ('text', 'questionnaire', 'question_type', 'order', 'is_required')
    list_filter = ('questionnaire',)
    search_fields = ('questionnaire',)

