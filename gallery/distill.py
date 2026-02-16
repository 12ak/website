"""Distill generator functions for the gallery app."""

from collections.abc import Iterator

from .models import Album


def get_published_albums() -> Iterator[tuple[str]]:
    """Generate slugs for all published albums."""
    for slug in Album.objects.filter(published=True).values_list("slug", flat=True):
        yield (slug,)
