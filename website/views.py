from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, render

from blog.models import Post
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
    context: dict = {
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
