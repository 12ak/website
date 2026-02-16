from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, render

from blog.models import Post
from core.models import SiteSettings
from gallery.models import Photo
from pages.models import Page

HOME_PHOTOS_LIMIT = 12
HOME_POSTS_LIMIT = 3


def page_detail(request: HttpRequest, slug: str) -> HttpResponse:
    """Generic view for static pages (about, contact, etc.)."""
    page = get_object_or_404(Page, slug=slug)
    return render(request, "page_detail.html", {"page": page})


def home(request: HttpRequest) -> HttpResponse:
    site_settings = SiteSettings.load()
    context: dict = {
        "photos": Photo.objects.select_related("album").filter(album__published=True)[
            :HOME_PHOTOS_LIMIT
        ],
        "blog_enabled": site_settings.blog_enabled,
    }
    if site_settings.blog_enabled:
        context["recent_posts"] = Post.objects.filter(published=True)[:HOME_POSTS_LIMIT]
    return render(request, "home.html", context)
