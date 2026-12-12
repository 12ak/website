from django.core.paginator import Paginator
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, render
from django.urls import reverse

from .models import Album

ALBUMS_PER_PAGE = 12


def album_list(request: HttpRequest, page: int | None = None) -> HttpResponse:
    albums = Album.objects.published_with_photos()
    paginator = Paginator(albums, ALBUMS_PER_PAGE)
    page_number = page if page is not None else request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    prev_url: str | None = None
    next_url: str | None = None
    if page_obj.has_previous():
        prev_num = page_obj.previous_page_number()
        prev_url = (
            reverse("gallery:album_list")
            if prev_num == 1
            else reverse("gallery:album_list_page", kwargs={"page": prev_num})
        )
    if page_obj.has_next():
        next_url = reverse(
            "gallery:album_list_page", kwargs={"page": page_obj.next_page_number()}
        )

    return render(
        request,
        "gallery/album_list.html",
        {"page_obj": page_obj, "prev_url": prev_url, "next_url": next_url},
    )


def album_detail(request: HttpRequest, slug: str) -> HttpResponse:
    album = get_object_or_404(
        Album.objects.prefetch_related("photos"),
        slug=slug,
        published=True,
    )
    photos = album.photos.all()
    return render(
        request, "gallery/album_detail.html", {"album": album, "photos": photos}
    )
