"""RSS feed for blog posts."""

from django.contrib.syndication.views import Feed

from .models import Post


class LatestPostsFeed(Feed):
    title = "Luke Blackman - Blog"
    description = "Latest blog posts from Luke Blackman"
    link = "/blog/"

    def items(self) -> list[Post]:
        return Post.objects.filter(published=True)[:10]

    def item_title(self, item: Post) -> str:
        return item.title

    def item_description(self, item: Post) -> str:
        return item.excerpt or item.content[:200]

    def item_link(self, item: Post) -> str:
        return item.get_absolute_url()

    def item_pubdate(self, item: Post):
        return item.created_at

    def item_updateddate(self, item: Post):
        return item.updated_at
