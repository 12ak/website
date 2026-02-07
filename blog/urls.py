from django_distill import distill_path

from . import views
from .models import Post, Tag

app_name = "blog"


def get_published_posts():
    for slug in Post.objects.filter(published=True).values_list("slug", flat=True):
        yield (slug,)


def get_tags():
    for slug in Tag.objects.values_list("slug", flat=True):
        yield (slug,)


urlpatterns = [
    distill_path("", views.post_list, name="post_list"),
    distill_path(
        "tag/<slug:slug>/",
        views.posts_by_tag,
        name="posts_by_tag",
        distill_func=get_tags,
    ),
    distill_path(
        "<slug:slug>/",
        views.post_detail,
        name="post_detail",
        distill_func=get_published_posts,
    ),
]
