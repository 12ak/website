from django_distill import distill_path

from . import views
from .distill import get_feed, get_published_posts, get_tags
from .feeds import LatestPostsFeed

app_name = "blog"

urlpatterns = [
    distill_path("", views.post_list, name="post_list"),
    distill_path(
        "feed/",
        LatestPostsFeed(),
        name="feed",
        distill_func=get_feed,
    ),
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
