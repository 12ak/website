"""Distill generator functions for the blog app."""

from collections.abc import Iterator
from math import ceil

from core.models import SiteSettings

from .models import Post, Tag
from .views import POSTS_PER_PAGE


def get_blog_index() -> Iterator[tuple[()]]:
    """Generate blog index only when blog is enabled."""
    if SiteSettings.load().blog_enabled:
        yield ()


def get_post_list_pages() -> Iterator[tuple[int]]:
    """Generate page numbers (2..N) for paginated blog listing."""
    if not SiteSettings.load().blog_enabled:
        return
    total_posts = Post.objects.filter(published=True).count()
    total_pages = ceil(total_posts / POSTS_PER_PAGE)
    for page_num in range(2, total_pages + 1):
        yield (page_num,)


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


def get_tag_pages() -> Iterator[dict[str, str | int]]:
    """Generate (slug, page) pairs (page 2..N) for paginated tag listings."""
    if not SiteSettings.load().blog_enabled:
        return
    for tag in Tag.objects.all():
        total_posts = Post.objects.filter(published=True, tags=tag).count()
        total_pages = ceil(total_posts / POSTS_PER_PAGE)
        for page_num in range(2, total_pages + 1):
            yield {"slug": tag.slug, "page": page_num}
