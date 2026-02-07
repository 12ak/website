from django.shortcuts import render

from blog.models import Post
from gallery.models import Photo


def about(request):
    return render(request, "about.html")


def contact(request):
    return render(request, "contact.html")


def home(request):
    recent_posts = Post.objects.filter(published=True)[:3]
    photos = Photo.objects.select_related("album").all()[:12]
    return render(
        request,
        "home.html",
        {"recent_posts": recent_posts, "photos": photos},
    )
