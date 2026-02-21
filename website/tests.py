from django.core.cache import cache
from django.test import RequestFactory, TestCase

from blog.models import Post
from core.models import SiteSettings
from gallery.models import Album, Photo
from pages.models import Page

from .context_processors import feature_flags
from .distill import get_all_pages


class HomeViewTest(TestCase):
    def setUp(self) -> None:
        # Pages may already exist from data migration, so use get_or_create
        Page.objects.get_or_create(
            slug="about", defaults={"title": "About", "content": "About content"}
        )
        Page.objects.get_or_create(
            slug="contact", defaults={"title": "Contact", "content": "Contact content"}
        )

    def test_home_view(self) -> None:
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)

    def test_home_shows_recent_posts(self) -> None:
        Post.objects.create(title="Test Post", content="Content", published=True)
        response = self.client.get("/")
        self.assertContains(response, "Test Post")

    def test_home_shows_photos(self) -> None:
        # Home page shows photos from the "portfolio" album
        album = Album.objects.create(
            title="Portfolio", slug="portfolio", published=True
        )
        Photo.objects.create(album=album, title="Test Photo", image="test.jpg")
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "test.jpg")

    def test_home_hides_posts_when_blog_disabled(self) -> None:
        Post.objects.create(title="Hidden Post", content="Content", published=True)
        settings = SiteSettings.load()
        settings.blog_enabled = False
        settings.save()
        cache.clear()

        response = self.client.get("/")
        self.assertNotContains(response, "Hidden Post")
        self.assertNotContains(response, "Latest Posts")

    def test_home_shows_posts_when_blog_enabled(self) -> None:
        Post.objects.create(title="Visible Post", content="Content", published=True)
        settings = SiteSettings.load()
        settings.blog_enabled = True
        settings.save()
        cache.clear()

        response = self.client.get("/")
        self.assertContains(response, "Visible Post")


class ContextProcessorTest(TestCase):
    """Tests for custom context processors."""

    def setUp(self) -> None:
        self.factory = RequestFactory()
        cache.clear()

    def tearDown(self) -> None:
        cache.clear()

    def test_feature_flags_includes_blog_enabled(self) -> None:
        """feature_flags should include blog_enabled in context."""
        request = self.factory.get("/")
        context = feature_flags(request)
        self.assertIn("blog_enabled", context)

    def test_feature_flags_reflects_settings(self) -> None:
        """feature_flags should reflect current SiteSettings."""
        settings = SiteSettings.load()
        settings.blog_enabled = False
        settings.save()
        cache.clear()

        request = self.factory.get("/")
        context = feature_flags(request)
        self.assertFalse(context["blog_enabled"])


class DistillTest(TestCase):
    """Tests for static site generation functions."""

    def test_get_all_pages_yields_slugs(self) -> None:
        """get_all_pages should yield slugs for all pages."""
        Page.objects.all().delete()
        Page.objects.create(title="Test Page", slug="test-page", content="Content")
        Page.objects.create(title="Another Page", slug="another", content="Content")

        slugs = [slug for (slug,) in get_all_pages()]
        self.assertIn("test-page", slugs)
        self.assertIn("another", slugs)

    def test_get_all_pages_empty_when_no_pages(self) -> None:
        """get_all_pages should return empty when no pages exist."""
        Page.objects.all().delete()
        slugs = list(get_all_pages())
        self.assertEqual(slugs, [])


class RSSFeedTest(TestCase):
    """Tests for the site-wide RSS feed."""

    def setUp(self) -> None:
        cache.clear()
        self.post = Post.objects.create(
            title="Test Post",
            content="This is the content of the test post.",
            excerpt="Short excerpt",
            published=True,
        )
        self.album = Album.objects.create(
            title="Test Album",
            description="Album description",
            published=True,
        )
        # Albums need at least one photo to appear in the feed
        Photo.objects.create(album=self.album, image="test.jpg")

    def tearDown(self) -> None:
        cache.clear()

    def test_feed_returns_200(self) -> None:
        response = self.client.get("/feed/")
        self.assertEqual(response.status_code, 200)

    def test_feed_content_type(self) -> None:
        response = self.client.get("/feed/")
        self.assertEqual(response["Content-Type"], "application/rss+xml; charset=utf-8")

    def test_feed_contains_post(self) -> None:
        response = self.client.get("/feed/")
        self.assertContains(response, "Test Post")

    def test_feed_contains_album(self) -> None:
        response = self.client.get("/feed/")
        self.assertContains(response, "New Album: Test Album")

    def test_feed_excludes_draft_posts(self) -> None:
        Post.objects.create(title="Draft Post", content="Content", published=False)
        response = self.client.get("/feed/")
        self.assertContains(response, "Test Post")
        self.assertNotContains(response, "Draft Post")

    def test_feed_excludes_draft_albums(self) -> None:
        draft = Album.objects.create(title="Draft Album", published=False)
        Photo.objects.create(album=draft, image="test.jpg")
        response = self.client.get("/feed/")
        self.assertContains(response, "Test Album")
        self.assertNotContains(response, "Draft Album")

    def test_feed_excludes_posts_when_blog_disabled(self) -> None:
        settings = SiteSettings.load()
        settings.blog_enabled = False
        settings.save()
        cache.clear()

        response = self.client.get("/feed/")
        self.assertNotContains(response, "Test Post")
        self.assertContains(response, "Test Album")
