"""Distill generator functions for the blog app."""

from .models import Post, Tag


def get_published_posts():
    """Generate slugs for all published posts."""
    for slug in Post.objects.filter(published=True).values_list("slug", flat=True):
        yield (slug,)


def get_tags():
    """Generate slugs for all tags."""
    for slug in Tag.objects.values_list("slug", flat=True):
        yield (slug,)
