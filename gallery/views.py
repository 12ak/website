from django.core.paginator import Paginator
from django.db.models import Count
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, render

from .models import Album

ALBUMS_PER_PAGE = 12


def album_list(request: HttpRequest) -> HttpResponse:
    albums = (
        Album.objects.filter(published=True)
        .annotate(photo_count=Count("photos"))
        .order_by("-created_at")
    )
    paginator = Paginator(albums, ALBUMS_PER_PAGE)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)
    return render(
        request, "gallery/album_list.html", {"page_obj": page_obj, "albums": page_obj}
    )


def album_detail(request: HttpRequest, slug: str) -> HttpResponse:
    album = get_object_or_404(Album, slug=slug, published=True)
    photos = album.photos.all()
    return render(
        request, "gallery/album_detail.html", {"album": album, "photos": photos}
    )
