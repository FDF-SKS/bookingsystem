"""Helpers for the nested wiki page menu."""
from collections import defaultdict

from .models import WikiPage


def section_tag_title(page) -> str | None:
    """Return the top-level section a page belongs to, used as a default tag.

    Section pages themselves (directly below the root) and their descendants
    share the section's title. The root page has no section tag.
    """
    if page.parent_id is None:
        return None
    node = page
    while node.parent is not None and node.parent.parent is not None:
        node = node.parent
    return node.title


def build_page_tree():
    """Return the wiki's page hierarchy as nested ``{'page', 'children'}`` nodes."""
    pages = list(WikiPage.objects.all().order_by('order', 'title'))
    by_parent = defaultdict(list)
    for page in pages:
        by_parent[page.parent_id].append(page)

    def make_node(page, ancestors):
        # The model forbids cycles, but a malformed row should not hang a page.
        if page.pk in ancestors:
            return {'page': page, 'children': []}
        seen = ancestors | {page.pk}
        return {
            'page': page,
            'children': [make_node(child, seen) for child in by_parent.get(page.pk, [])],
        }

    return [make_node(page, frozenset()) for page in by_parent.get(None, [])]
