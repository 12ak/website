from django.shortcuts import get_object_or_404, render

from .models import Album


def album_list(request):
    albums = Album.objects.all()
    return render(request, "gallery/album_list.html", {"albums": albums})


def album_detail(request, slug):
    album = get_object_or_404(Album, slug=slug)
    photos = album.photos.all()
    return render(
        request, "gallery/album_detail.html", {"album": album, "photos": photos}
    )
