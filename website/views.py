from django.shortcuts import get_object_or_404, render

from blog.models import Post
from gallery.models import Photo
from pages.models import Page


def about(request):
    page = get_object_or_404(Page, slug="about")
    return render(request, "about.html", {"page": page})


def contact(request):
    page = get_object_or_404(Page, slug="contact")
    return render(request, "contact.html", {"page": page})


def home(request):
    recent_posts = Post.objects.filter(published=True)[:3]
    photos = Photo.objects.select_related("album").all()[:12]
    return render(
        request,
        "home.html",
        {"recent_posts": recent_posts, "photos": photos},
    )
