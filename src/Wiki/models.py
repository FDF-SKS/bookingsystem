from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models.signals import post_delete
from django.dispatch import receiver
from django.urls import reverse
from django.utils.text import slugify

# Django's slugify drops Danish characters. Transliterate them first so a title
# like "Sådan gør du" becomes "saadan-goer-du" instead of "sdan-gr-du".
DANISH_SLUG_TRANSLATION = str.maketrans(
    {
        'æ': 'ae',
        'ø': 'oe',
        'å': 'aa',
        'Æ': 'Ae',
        'Ø': 'Oe',
        'Å': 'Aa',
    }
)


def slugify_title(title: str) -> str:
    """Return a URL-safe slug for a wiki title."""
    return slugify(title.translate(DANISH_SLUG_TRANSLATION)) or 'side'


MAX_ATTACHMENT_BYTES = 25 * 1024 * 1024


def validate_attachment_size(value):
    if value.size > MAX_ATTACHMENT_BYTES:
        raise ValidationError('Filen må højst være 25 MB.')


class WikiTag(models.Model):
    """A label used to group and filter wiki pages."""

    name = models.CharField(max_length=40, unique=True, verbose_name='Navn')
    slug = models.SlugField(max_length=60, unique=True, blank=True, verbose_name='URL-navn')

    class Meta:
        ordering = ['name']
        verbose_name = 'Wiki-tag'
        verbose_name_plural = 'Wiki-tags'

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = self._unique_slug()
        super().save(*args, **kwargs)

    def _unique_slug(self) -> str:
        base = slugify_title(self.name)
        candidate = base
        suffix = 2
        while WikiTag.objects.filter(slug=candidate).exclude(pk=self.pk).exists():
            candidate = f'{base}-{suffix}'
            suffix += 1
        return candidate

    def get_absolute_url(self):
        return f"{reverse('Wiki_WikiPage_list')}?tag={self.slug}"


class WikiPage(models.Model):
    """A single page in the wiki, optionally nested under another page."""

    title = models.CharField(max_length=200, verbose_name='Titel')
    slug = models.SlugField(
        max_length=220,
        unique=True,
        blank=True,
        verbose_name='URL-navn',
        help_text='Lad feltet stå tomt for at generere det automatisk ud fra titlen.',
    )
    parent = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        related_name='children',
        null=True,
        blank=True,
        verbose_name='Overordnet side',
    )
    content = models.TextField(blank=True, verbose_name='Indhold')
    tags = models.ManyToManyField(
        WikiTag,
        blank=True,
        related_name='pages',
        verbose_name='Tags',
    )
    order = models.PositiveIntegerField(
        default=0,
        verbose_name='Rækkefølge',
        help_text='Sider med lavere tal vises først i menuen.',
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='wiki_pages_created',
        verbose_name='Oprettet af',
    )
    created = models.DateTimeField(auto_now_add=True, editable=False)
    last_updated = models.DateTimeField(auto_now=True, editable=False)

    class Meta:
        ordering = ['order', 'title']
        verbose_name = 'Wikiside'
        verbose_name_plural = 'Wikisider'
        indexes = [
            models.Index(fields=['parent', 'order']),
        ]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = self._unique_slug()
        super().save(*args, **kwargs)

    def _unique_slug(self) -> str:
        base = slugify_title(self.title)
        candidate = base
        suffix = 2
        while WikiPage.objects.filter(slug=candidate).exclude(pk=self.pk).exists():
            candidate = f'{base}-{suffix}'
            suffix += 1
        return candidate

    def clean(self):
        super().clean()
        if not self.parent_id:
            return
        if self.parent_id == self.pk:
            raise ValidationError({'parent': 'En side kan ikke være sin egen overordnede side.'})
        seen = {self.pk}
        ancestor = self.parent
        while ancestor is not None:
            if ancestor.pk in seen:
                raise ValidationError(
                    {'parent': 'Denne placering ville skabe en cirkel i sidestrukturen.'}
                )
            seen.add(ancestor.pk)
            ancestor = ancestor.parent

    def get_absolute_url(self):
        return reverse('Wiki_WikiPage_detail', args=(self.slug,))

    def get_update_url(self):
        return reverse('Wiki_WikiPage_update', args=(self.slug,))

    def get_delete_url(self):
        return reverse('Wiki_WikiPage_delete', args=(self.slug,))

    def get_ancestors(self):
        """Return ancestors from the root down to the direct parent."""
        ancestors = []
        seen = set()
        node = self.parent
        while node is not None and node.pk not in seen:
            ancestors.append(node)
            seen.add(node.pk)
            node = node.parent
        return list(reversed(ancestors))

    def get_descendants(self):
        """Return every page below this one, depth first."""
        descendants = []
        for child in self.children.all().order_by('order', 'title'):
            descendants.append(child)
            descendants.extend(child.get_descendants())
        return descendants

    def get_descendant_ids(self):
        return [page.pk for page in self.get_descendants()]

    @property
    def breadcrumb(self) -> str:
        return ' / '.join([page.title for page in self.get_ancestors()] + [self.title])


class WikiAttachment(models.Model):
    """A file uploaded to a wiki page."""

    page = models.ForeignKey(
        WikiPage,
        on_delete=models.CASCADE,
        related_name='attachments',
        verbose_name='Side',
    )
    file = models.FileField(
        upload_to='wiki/files/%Y/%m/',
        validators=[validate_attachment_size],
        verbose_name='Fil',
    )
    title = models.CharField(
        max_length=150,
        blank=True,
        verbose_name='Titel',
        help_text='Lad feltet stå tomt for at bruge filnavnet.',
    )
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='wiki_attachments',
        verbose_name='Uploadet af',
    )
    created = models.DateTimeField(auto_now_add=True, editable=False)

    class Meta:
        ordering = ['title', 'created']
        verbose_name = 'Vedhæftet fil'
        verbose_name_plural = 'Vedhæftede filer'

    def __str__(self):
        return self.title or self.filename

    def save(self, *args, **kwargs):
        if not self.title.strip():
            self.title = self.filename[:150]
        super().save(*args, **kwargs)

    @property
    def filename(self) -> str:
        return Path(self.file.name).name

    @property
    def is_image(self) -> bool:
        suffix = Path(self.file.name).suffix.lower()
        return suffix in {'.png', '.jpg', '.jpeg', '.gif', '.webp', '.svg', '.avif'}


@receiver(post_delete, sender=WikiAttachment)
def delete_attachment_file(sender, instance, **kwargs):
    """Remove the stored file when its database row is deleted (or cascaded)."""
    if instance.file:
        instance.file.delete(save=False)
