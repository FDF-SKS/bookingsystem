"""Give existing wiki pages a default tag based on their section."""
from django.db import migrations
from django.utils.text import slugify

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


def _unique_slug(name, used):
    base = slugify(name.translate(DANISH_SLUG_TRANSLATION)) or 'tag'
    candidate = base
    suffix = 2
    while candidate in used:
        candidate = f'{base}-{suffix}'
        suffix += 1
    used.add(candidate)
    return candidate


def tag_pages_by_section(apps, schema_editor):
    WikiPage = apps.get_model('Wiki', 'WikiPage')
    WikiTag = apps.get_model('Wiki', 'WikiTag')

    pages = list(WikiPage.objects.all())
    by_id = {page.pk: page for page in pages}
    used_slugs = set(WikiTag.objects.values_list('slug', flat=True))
    tags_by_title = {}

    for page in pages:
        node = page
        while node.parent_id is not None:
            parent = by_id.get(node.parent_id)
            if parent is None or parent.parent_id is None:
                break
            node = parent

        if node.parent_id is None:
            continue

        title = node.title
        tag = tags_by_title.get(title)
        if tag is None:
            tag = WikiTag.objects.filter(name=title).first()
            if tag is None:
                tag = WikiTag.objects.create(
                    name=title,
                    slug=_unique_slug(title, used_slugs),
                )
            tags_by_title[title] = tag
        page.tags.add(tag)


class Migration(migrations.Migration):

    dependencies = [
        ('Wiki', '0002_wikitag_wikiattachment_wikipage_tags'),
    ]

    operations = [
        migrations.RunPython(tag_pages_by_section, migrations.RunPython.noop),
    ]
