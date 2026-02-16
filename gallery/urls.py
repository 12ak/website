from django_distill import distill_path

from . import views
from .distill import get_published_albums

app_name = "gallery"

urlpatterns = [
    distill_path("", views.album_list, name="album_list"),
    distill_path(
        "<slug:slug>/",
        views.album_detail,
        name="album_detail",
        distill_func=get_published_albums,
    ),
]
