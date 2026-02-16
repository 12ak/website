"""Distill generator functions for the gallery app."""

from .models import Album


def get_published_albums():
    """Generate slugs for all published albums."""
    for slug in Album.objects.filter(published=True).values_list("slug", flat=True):
        yield (slug,)
