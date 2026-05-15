from django.contrib import admin

from questionnaires.models import Questionnaire


@admin.register(Questionnaire)
class QuestionnaireAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'version')
    list_filter = ('category',)
    search_fields = ('name','category__name', 'category__slug')

