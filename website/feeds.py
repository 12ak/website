"""RSS feed for site content (blog posts and albums)."""

from datetime import datetime
from itertools import islice
from typing import Any

from django.conf import settings
from django.contrib.syndication.views import Feed
from django.db.models import Count, Value
from django.db.models.functions import Coalesce

from blog.models import Post
from core.models import SiteSettings
from gallery.models import Album

FEED_ITEM_LIMIT = 20
SITE_URL = getattr(settings, "SITE_URL", "https://lukeblackman.com")


class SiteFeed(Feed):
    title = "Luke Blackman"
    description = "Latest posts and albums from Luke Blackman"
    link = SITE_URL

    def items(self) -> list[Any]:
        """Return combined list of posts and albums, sorted by date."""
        site_settings = SiteSettings.load()

        # Get published albums with at least one photo
        albums = list(
            Album.objects.filter(published=True)
            .annotate(photo_count=Count("photos"), item_type=Value("album"))
            .filter(photo_count__gt=0)
            .values(
                "title", "description", "slug", "created_at", "updated_at", "item_type"
            )
        )

        # Get published posts (if blog enabled)
        posts = []
        if site_settings.blog_enabled:
            posts = list(
                Post.objects.filter(published=True)
                .annotate(
                    item_type=Value("post"),
                    description=Coalesce("excerpt", "content"),
                )
                .values(
                    "title",
                    "description",
                    "slug",
                    "created_at",
                    "updated_at",
                    "item_type",
                )
            )

        # Combine and sort by created_at descending
        combined = sorted(
            albums + posts,
            key=lambda x: x["created_at"],
            reverse=True,
        )

        return list(islice(combined, FEED_ITEM_LIMIT))

    def item_title(self, item: dict) -> str:
        prefix = "New Album: " if item["item_type"] == "album" else ""
        return f"{prefix}{item['title']}"

    def item_description(self, item: dict) -> str:
        description = item.get("description") or ""
        return description[:200] if len(description) > 200 else description

    def item_link(self, item: dict) -> str:
        if item["item_type"] == "album":
            return f"{SITE_URL}/gallery/{item['slug']}/"
        return f"{SITE_URL}/blog/{item['slug']}/"

    def item_pubdate(self, item: dict) -> datetime:
        return item["created_at"]

    def item_updateddate(self, item: dict) -> datetime:
        return item["updated_at"]
