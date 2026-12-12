from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

from core.models import SiteSettings

from .distill import (
    get_blog_index,
    get_post_list_pages,
    get_published_posts,
    get_tag_pages,
    get_tags,
)
from .models import Post, PostImage, Tag
from .views import POSTS_PER_PAGE


class TagModelTest(TestCase):
    def test_slug_auto_generated(self) -> None:
        tag = Tag.objects.create(name="Test Tag")
        self.assertEqual(tag.slug, "test-tag")

    def test_str_returns_name(self) -> None:
        tag = Tag.objects.create(name="Photography")
        self.assertEqual(str(tag), "Photography")


class PublishedManagerTest(TestCase):
    def setUp(self) -> None:
        self.published_post = Post.objects.create(
            title="Published", content="Content", published=True
        )
        self.draft_post = Post.objects.create(
            title="Draft", content="Content", published=False
        )

    def test_returns_only_published_posts(self) -> None:
        """PublishedManager should only return published posts."""
        posts = list(Post.published_objects.all())
        self.assertEqual(len(posts), 1)
        self.assertEqual(posts[0], self.published_post)

    def test_excludes_draft_posts(self) -> None:
        """PublishedManager should exclude draft posts."""
        posts = Post.published_objects.all()
        self.assertNotIn(self.draft_post, posts)

    def test_regular_manager_returns_all(self) -> None:
        """Regular manager should return all posts."""
        posts = Post.objects.all()
        self.assertEqual(posts.count(), 2)


class PostModelTest(TestCase):
    def test_slug_auto_generated(self) -> None:
        post = Post.objects.create(title="My First Post", content="Hello world")
        self.assertEqual(post.slug, "my-first-post")

    def test_str_returns_title(self) -> None:
        post = Post.objects.create(title="Test Post", content="Content")
        self.assertEqual(str(post), "Test Post")

    def test_default_not_published(self) -> None:
        post = Post.objects.create(title="Draft", content="Content")
        self.assertFalse(post.published)

    def test_ordering_by_created_at_desc(self) -> None:
        post1 = Post.objects.create(title="First", content="Content")
        post2 = Post.objects.create(title="Second", content="Content")
        posts = list(Post.objects.all())
        self.assertEqual(posts[0], post2)
        self.assertEqual(posts[1], post1)


class PostImageModelTest(TestCase):
    def setUp(self) -> None:
        self.post = Post.objects.create(title="Test Post", content="Content")

    def test_str_returns_post_title_and_order(self) -> None:
        image = PostImage.objects.create(post=self.post, image="test.jpg", order=1)
        self.assertEqual(str(image), "Test Post - image 1")


class BlogViewsTest(TestCase):
    def setUp(self) -> None:
        self.published_post = Post.objects.create(
            title="Published Post", content="Content", published=True
        )
        self.draft_post = Post.objects.create(
            title="Draft Post", content="Content", published=False
        )
        self.tag = Tag.objects.create(name="Django")
        self.published_post.tags.add(self.tag)

    def test_post_list_shows_published_only(self) -> None:
        response = self.client.get(reverse("blog:post_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Published Post")
        self.assertNotContains(response, "Draft Post")

    def test_post_detail_shows_published(self) -> None:
        response = self.client.get(
            reverse("blog:post_detail", args=[self.published_post.slug])
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Published Post")

    def test_post_detail_404_for_draft(self) -> None:
        response = self.client.get(
            reverse("blog:post_detail", args=[self.draft_post.slug])
        )
        self.assertEqual(response.status_code, 404)

    def test_posts_by_tag(self) -> None:
        response = self.client.get(reverse("blog:posts_by_tag", args=[self.tag.slug]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Published Post")

    def test_posts_by_tag_404_for_nonexistent(self) -> None:
        response = self.client.get(reverse("blog:posts_by_tag", args=["nonexistent"]))
        self.assertEqual(response.status_code, 404)

    def test_post_detail_renders_markdown(self) -> None:
        md_post = Post.objects.create(
            title="Markdown Post", content="Hello **world**", published=True
        )
        response = self.client.get(reverse("blog:post_detail", args=[md_post.slug]))
        self.assertContains(response, "<strong>world</strong>")

    def test_blog_disabled_returns_404_and_skips_distill(self) -> None:
        settings = SiteSettings.load()
        settings.blog_enabled = False
        settings.save()
        cache.clear()
        try:
            self.assertEqual(self.client.get(reverse("blog:post_list")).status_code, 404)
            self.assertEqual(
                self.client.get(
                    reverse("blog:post_detail", args=[self.published_post.slug])
                ).status_code,
                404,
            )
            self.assertEqual(
                self.client.get(
                    reverse("blog:posts_by_tag", args=[self.tag.slug])
                ).status_code,
                404,
            )
            self.assertEqual(list(get_blog_index()), [])
            self.assertEqual(list(get_published_posts()), [])
            self.assertEqual(list(get_tags()), [])
            self.assertEqual(list(get_post_list_pages()), [])
            self.assertEqual(list(get_tag_pages()), [])
        finally:
            settings.blog_enabled = True
            settings.save()
            cache.clear()

    def test_blog_distill_and_static_pagination(self) -> None:
        for i in range(POSTS_PER_PAGE):
            post = Post.objects.create(
                title=f"Extra Post {i}", content="Body", published=True
            )
            post.tags.add(self.tag)

        self.assertEqual(list(get_blog_index()), [()])
        self.assertEqual(list(get_post_list_pages()), [(2,)])
        self.assertEqual(
            list(get_tag_pages()), [{"slug": self.tag.slug, "page": 2}]
        )

        page2 = self.client.get(reverse("blog:post_list_page", kwargs={"page": 2}))
        self.assertEqual(page2.status_code, 200)
        self.assertContains(page2, reverse("blog:post_list"))

        tag_page2 = self.client.get(
            reverse(
                "blog:posts_by_tag_page", kwargs={"slug": self.tag.slug, "page": 2}
            )
        )
        self.assertEqual(tag_page2.status_code, 200)
