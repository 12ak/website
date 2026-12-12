"""Distill generator functions for the gallery app."""

from collections.abc import Iterator
from math import ceil

from .models import Album
from .views import ALBUMS_PER_PAGE


def get_album_list_pages() -> Iterator[tuple[int]]:
    """Generate page numbers (2..N) for paginated gallery listing."""
    total_albums = Album.objects.published_with_photos().count()
    total_pages = ceil(total_albums / ALBUMS_PER_PAGE)
    for page_num in range(2, total_pages + 1):
        yield (page_num,)


def get_published_albums() -> Iterator[tuple[str]]:
    """Generate slugs for all published albums."""
    for slug in Album.objects.filter(published=True).values_list("slug", flat=True):
        yield (slug,)
