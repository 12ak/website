from django.db.models import Count, Prefetch
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, render

from blog.models import Post
from core.models import SiteSettings
from gallery.models import Album, Photo
from pages.models import Page

HOME_PHOTOS_LIMIT = 12
HOME_POSTS_LIMIT = 3
HOME_ALBUMS_LIMIT = 1


def page_detail(request: HttpRequest, slug: str) -> HttpResponse:
    """Generic view for static pages (about, contact, etc.)."""
    page = get_object_or_404(Page, slug=slug)
    return render(request, "page_detail.html", {"page": page})


def home(request: HttpRequest) -> HttpResponse:
    site_settings = SiteSettings.load()
    context: dict = {
        "photos": Photo.objects.select_related("album").filter(
            album__published=True, album__slug="portfolio"
        )[:HOME_PHOTOS_LIMIT],
        "recent_albums": Album.objects.filter(published=True)
        .exclude(slug="portfolio")
        .annotate(photo_count=Count("photos"))
        .filter(photo_count__gt=0)
        .prefetch_related(
            Prefetch(
                "photos",
                queryset=Photo.objects.order_by("order", "-uploaded_at")[:50],
                to_attr="preview_photos",
            )
        )
        .order_by("order", "-created_at")[:HOME_ALBUMS_LIMIT],
        "blog_enabled": site_settings.blog_enabled,
    }
    if site_settings.blog_enabled:
        context["recent_posts"] = Post.objects.filter(published=True)[:HOME_POSTS_LIMIT]
    return render(request, "home.html", context)
