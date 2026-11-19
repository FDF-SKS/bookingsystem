from django.contrib import admin
from django_tiptap_editor.admin.mixin import TipTapModelAdminMixin
from import_export.admin import ImportExportModelAdmin
from unfold.admin import ModelAdmin, TabularInline

from .models import WikiAttachment, WikiPage, WikiTag


class WikiAttachmentInline(TabularInline):
    model = WikiAttachment
    extra = 0
    fields = ('title', 'file', 'uploaded_by', 'created')
    readonly_fields = ('created',)


@admin.register(WikiTag)
class WikiTagAdmin(ModelAdmin):
    list_display = ('name', 'slug')
    search_fields = ('name',)
    readonly_fields = ('slug',)


@admin.register(WikiPage)
class WikiPageAdmin(TipTapModelAdminMixin, ModelAdmin, ImportExportModelAdmin):
    tiptap_fields = ['content']
    list_display = ('title', 'parent', 'order', 'last_updated')
    list_filter = ('parent', 'tags')
    search_fields = ('title', 'content', 'tags__name')
    readonly_fields = ('created', 'last_updated')
    filter_horizontal = ('tags',)
    inlines = [WikiAttachmentInline]

    def save_model(self, request, obj, form, change):
        if not obj.created_by_id:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)
