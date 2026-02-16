from django.test import TestCase
from django.urls import reverse

from .models import Post, PostImage, Tag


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


class RSSFeedTest(TestCase):
    def setUp(self) -> None:
        self.post = Post.objects.create(
            title="Test Post",
            content="This is the content of the test post.",
            excerpt="Short excerpt",
            published=True,
        )

    def test_feed_returns_200(self) -> None:
        response = self.client.get(reverse("blog:feed"))
        self.assertEqual(response.status_code, 200)

    def test_feed_content_type(self) -> None:
        response = self.client.get(reverse("blog:feed"))
        self.assertEqual(response["Content-Type"], "application/rss+xml; charset=utf-8")

    def test_feed_contains_post(self) -> None:
        response = self.client.get(reverse("blog:feed"))
        self.assertContains(response, "Test Post")
        self.assertContains(response, "Short excerpt")

    def test_feed_excludes_drafts(self) -> None:
        Post.objects.create(title="Draft Post", content="Content", published=False)
        response = self.client.get(reverse("blog:feed"))
        self.assertContains(response, "Test Post")
        self.assertNotContains(response, "Draft Post")
