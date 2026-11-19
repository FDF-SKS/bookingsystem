from django import forms
from django.conf import settings
from django_tiptap_editor.forms.fields import TipTapFormField
from django_tiptap_editor.widgets.tiptap_widget import TipTapWidget

from .models import WikiAttachment, WikiPage, WikiTag

# Reuse the project's TipTap toolbar and image settings, with room for a long
# article. Keeping this derived from settings means the wiki editor follows the
# rest of the site when the default toolbar changes.
WIKI_TIPTAP_CONFIG = {
    **dict(getattr(settings, 'TIPTAP_DEFAULT_CONFIG', {})),
    'height': '520px',
}


class WikiPageForm(forms.ModelForm):
    content = TipTapFormField(
        label='Indhold',
        required=False,
        widget=TipTapWidget(
            config=WIKI_TIPTAP_CONFIG,
            attrs={'class': 'form-control', 'rows': 20},
        ),
    )
    tag_names = forms.CharField(
        label='Tags',
        required=False,
        widget=forms.TextInput(
            attrs={
                'class': 'form-control',
                'placeholder': 'F.eks. bookinger, sjak',
                'list': 'wiki-tag-options',
                'autocomplete': 'off',
            }
        ),
        help_text='Adskil flere tags med komma. Nye tags oprettes automatisk.',
    )

    class Meta:
        model = WikiPage
        fields = ['title', 'parent', 'order', 'content']
        labels = {
            'title': 'Titel',
            'parent': 'Overordnet side',
            'order': 'Rækkefølge',
        }
        widgets = {
            'title': forms.TextInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'F.eks. Sådan booker du et løb',
                }
            ),
            'parent': forms.Select(attrs={'class': 'form-select'}),
            'order': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['parent'].required = False
        self.fields['parent'].empty_label = 'Ingen overordnet side (rod)'

        queryset = WikiPage.objects.all().order_by('title')
        if self.instance.pk:
            excluded_ids = [self.instance.pk, *self.instance.get_descendant_ids()]
            queryset = queryset.exclude(pk__in=excluded_ids)
            self.fields['tag_names'].initial = ', '.join(
                self.instance.tags.values_list('name', flat=True).order_by('name')
            )
        self.fields['parent'].queryset = queryset

    def clean_tag_names(self):
        names = []
        seen = set()
        for name in self.cleaned_data.get('tag_names', '').split(','):
            name = name.strip()
            key = name.casefold()
            if name and key not in seen:
                seen.add(key)
                names.append(name)
        return names

    def save(self, commit=True):
        page = super().save(commit=commit)
        if commit:
            tags = []
            for name in self.cleaned_data.get('tag_names') or []:
                tag = WikiTag.objects.filter(name__iexact=name).first()
                if tag is None:
                    tag = WikiTag.objects.create(name=name)
                tags.append(tag)
            page.tags.set(tags)
        return page


class WikiAttachmentForm(forms.ModelForm):
    class Meta:
        model = WikiAttachment
        fields = ['title', 'file']
        widgets = {
            'title': forms.TextInput(
                attrs={
                    'class': 'form-control form-control-sm',
                    'placeholder': 'Titel (valgfri)',
                    'aria-label': 'Filens titel',
                }
            ),
            'file': forms.ClearableFileInput(
                attrs={
                    'class': 'form-control form-control-sm',
                    'aria-label': 'Vælg fil',
                }
            ),
        }
