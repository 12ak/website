"""Distill generator functions for the website app."""

from collections.abc import Iterator

from pages.models import Page


def get_all_pages() -> Iterator[tuple[str]]:
    """Generate slugs for all static pages."""
    for slug in Page.objects.values_list("slug", flat=True):
        yield (slug,)


def get_feed() -> Iterator[tuple[()]]:
    """Generate empty tuple for feed URL (no parameters needed)."""
    yield ()
