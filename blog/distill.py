"""Distill generator functions for the blog app."""

from collections.abc import Iterator

from core.models import SiteSettings

from .models import Post, Tag


def get_published_posts() -> Iterator[tuple[str]]:
    """Generate slugs for all published posts."""
    if not SiteSettings.load().blog_enabled:
        return
    for slug in Post.objects.filter(published=True).values_list("slug", flat=True):
        yield (slug,)


def get_tags() -> Iterator[tuple[str]]:
    """Generate slugs for all tags."""
    if not SiteSettings.load().blog_enabled:
        return
    for slug in Tag.objects.values_list("slug", flat=True):
        yield (slug,)


def get_feed() -> Iterator[tuple[()]]:
    """Generate empty tuple for feed URL (no parameters needed)."""
    if not SiteSettings.load().blog_enabled:
        return
    yield ()
