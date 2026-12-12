from django_distill import distill_path

from . import views
from .distill import (
    get_blog_index,
    get_post_list_pages,
    get_published_posts,
    get_tag_pages,
    get_tags,
)

app_name = "blog"

urlpatterns = [
    distill_path("", views.post_list, name="post_list", distill_func=get_blog_index),
    distill_path(
        "page/<int:page>/",
        views.post_list,
        name="post_list_page",
        distill_func=get_post_list_pages,
    ),
    distill_path(
        "tag/<slug:slug>/",
        views.posts_by_tag,
        name="posts_by_tag",
        distill_func=get_tags,
    ),
    distill_path(
        "tag/<slug:slug>/page/<int:page>/",
        views.posts_by_tag,
        name="posts_by_tag_page",
        distill_func=get_tag_pages,
    ),
    distill_path(
        "<slug:slug>/",
        views.post_detail,
        name="post_detail",
        distill_func=get_published_posts,
    ),
]
