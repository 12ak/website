from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, render

from blog.models import Post
from gallery.models import Photo
from pages.models import Page


def page_detail(request: HttpRequest, slug: str) -> HttpResponse:
    """Generic view for static pages (about, contact, etc.)."""
    page = get_object_or_404(Page, slug=slug)
    return render(request, "page_detail.html", {"page": page})


def home(request: HttpRequest) -> HttpResponse:
    recent_posts = Post.objects.filter(published=True)[:3]
    photos = Photo.objects.select_related("album").filter(album__published=True)[:12]
    return render(
        request,
        "home.html",
        {"recent_posts": recent_posts, "photos": photos},
    )
