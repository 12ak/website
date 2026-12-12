from typing import Any

from django.conf import settings
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, render
from django.urls import reverse

from blog.models import Post, Tag
from core.models import SiteSettings
from gallery.models import Album, Photo
from pages.models import Page

HOME_PHOTOS_LIMIT = 12
HOME_POSTS_LIMIT = 3


def page_detail(request: HttpRequest, slug: str) -> HttpResponse:
    """Generic view for static pages (about, contact, etc.)."""
    page = get_object_or_404(Page.objects.prefetch_related("photos"), slug=slug)
    return render(request, "page_detail.html", {"page": page})


def home(request: HttpRequest) -> HttpResponse:
    site_settings = SiteSettings.load()
    context: dict[str, Any] = {
        "photos": Photo.objects.select_related("album").filter(
            album__published=True, album__slug="portfolio"
        )[:HOME_PHOTOS_LIMIT],
        "recent_albums": Album.objects.published_with_photos(homepage_only=True),
        "blog_enabled": site_settings.blog_enabled,
    }
    if site_settings.blog_enabled:
        context["recent_posts"] = Post.published_objects.prefetch_related("tags")[
            :HOME_POSTS_LIMIT
        ]
    return render(request, "home.html", context)


def robots_txt(request: HttpRequest) -> HttpResponse:
    """Serve robots.txt for search engine crawlers."""
    site_url = getattr(settings, "SITE_URL", "https://lukeblackman.com")
    lines = [
        "User-agent: *",
        "Allow: /",
        "",
        f"Sitemap: {site_url}/sitemap.xml",
        "",
    ]
    return HttpResponse("\n".join(lines), content_type="text/plain; charset=utf-8")


def sitemap_xml(request: HttpRequest) -> HttpResponse:
    """Generate XML sitemap of all public URLs."""
    site_url = getattr(settings, "SITE_URL", "https://lukeblackman.com")
    site_settings = SiteSettings.load()

    urls: list[dict[str, Any]] = [
        {"loc": f"{site_url}{reverse('home')}", "lastmod": None},
        {"loc": f"{site_url}{reverse('gallery:album_list')}", "lastmod": None},
    ]

    for album in Album.objects.filter(published=True):
        urls.append(
            {
                "loc": f"{site_url}{album.get_absolute_url()}",
                "lastmod": album.updated_at,
            }
        )

    for page in Page.objects.all():
        urls.append(
            {
                "loc": f"{site_url}{page.get_absolute_url()}",
                "lastmod": page.updated_at,
            }
        )

    if site_settings.blog_enabled:
        urls.append({"loc": f"{site_url}{reverse('blog:post_list')}", "lastmod": None})
        for post in Post.objects.filter(published=True):
            urls.append(
                {
                    "loc": f"{site_url}{post.get_absolute_url()}",
                    "lastmod": post.updated_at,
                }
            )
        for tag in Tag.objects.all():
            urls.append(
                {"loc": f"{site_url}{tag.get_absolute_url()}", "lastmod": None}
            )

    return render(
        request,
        "sitemap.xml",
        {"urls": urls},
        content_type="application/xml; charset=utf-8",
    )


def error_404_page(request: HttpRequest) -> HttpResponse:
    """Render static 404.html for GitHub Pages."""
    return render(request, "404.html", status=404)
