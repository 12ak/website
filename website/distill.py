"""Distill generator functions for the website app."""

from pages.models import Page


def get_all_pages():
    """Generate slugs for all static pages."""
    for slug in Page.objects.values_list("slug", flat=True):
        yield (slug,)
