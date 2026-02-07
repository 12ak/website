from django_distill import distill_path

from . import views
from .models import Album

app_name = "gallery"


def get_all_albums():
    for slug in Album.objects.values_list("slug", flat=True):
        yield (slug,)


urlpatterns = [
    distill_path("", views.album_list, name="album_list"),
    distill_path(
        "<slug:slug>/",
        views.album_detail,
        name="album_detail",
        distill_func=get_all_albums,
    ),
]
