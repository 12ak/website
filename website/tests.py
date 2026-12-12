import tempfile

from django.core.cache import cache
from django.test import RequestFactory, TestCase, override_settings

from blog.models import Post, Tag
from core.models import SiteSettings
from core.tests import make_test_image
from gallery.models import Album, Photo
from pages.models import Page

from .context_processors import feature_flags
from .distill import get_all_pages


class HomeViewTest(TestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self._override = override_settings(MEDIA_ROOT=self._tmpdir.name)
        self._override.enable()
        # Pages may already exist from data migration, so use get_or_create
        Page.objects.get_or_create(
            slug="about", defaults={"title": "About", "content": "About content"}
        )
        Page.objects.get_or_create(
            slug="contact", defaults={"title": "Contact", "content": "Contact content"}
        )

    def tearDown(self) -> None:
        self._override.disable()
        self._tmpdir.cleanup()

    def test_home_view(self) -> None:
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)

    def test_home_shows_recent_posts(self) -> None:
        Post.objects.create(title="Test Post", content="Content", published=True)
        response = self.client.get("/")
        self.assertContains(response, "Test Post")

    def test_home_shows_photos_with_webp_picture(self) -> None:
        # Home page shows photos from the "portfolio" album
        album = Album.objects.create(
            title="Portfolio", slug="portfolio", published=True
        )
        Photo.objects.create(
            album=album,
            title="Test Photo",
            image=make_test_image("portfolio.jpg", size=(600, 400)),
        )
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "<picture>")
        self.assertContains(response, 'type="image/webp"')
        self.assertContains(response, "--photo-w:")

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
        """feature_flags should include blog_enabled and site_url in context."""
        request = self.factory.get("/")
        context = feature_flags(request)
        self.assertIn("blog_enabled", context)
        self.assertIn("site_url", context)

    def test_feature_flags_reflects_settings(self) -> None:
        """feature_flags should reflect current SiteSettings."""
        settings = SiteSettings.load()
        settings.blog_enabled = False
        settings.save()
        cache.clear()

        request = self.factory.get("/")
        context = feature_flags(request)
        self.assertFalse(context["blog_enabled"])

    @override_settings(DEBUG=True, GOOGLE_ANALYTICS_ID="G-TEST123")
    def test_google_analytics_disabled_in_debug(self) -> None:
        request = self.factory.get("/")
        context = feature_flags(request)
        self.assertEqual(context["google_analytics_id"], "")

    @override_settings(DEBUG=False, GOOGLE_ANALYTICS_ID="G-TEST123")
    def test_google_analytics_enabled_in_production(self) -> None:
        request = self.factory.get("/")
        context = feature_flags(request)
        self.assertEqual(context["google_analytics_id"], "G-TEST123")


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


class SEORoutesTest(TestCase):
    """Tests for robots.txt, sitemap.xml, and static 404.html."""

    def setUp(self) -> None:
        cache.clear()
        self.album = Album.objects.create(title="Published Album", published=True)
        self.draft_album = Album.objects.create(title="Draft Album", published=False)
        self.post = Post.objects.create(
            title="Published Post", content="Body", published=True
        )
        self.tag = Tag.objects.create(name="Travel")
        self.post.tags.add(self.tag)

    def tearDown(self) -> None:
        cache.clear()

    def test_robots_txt(self) -> None:
        response = self.client.get("/robots.txt")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/plain; charset=utf-8")
        self.assertContains(response, "User-agent: *")
        self.assertContains(response, "Sitemap:")

    def test_sitemap_xml_respects_blog_flag(self) -> None:
        response = self.client.get("/sitemap.xml")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/xml; charset=utf-8")
        self.assertContains(response, self.album.get_absolute_url())
        self.assertNotContains(response, self.draft_album.get_absolute_url())
        self.assertContains(response, self.post.get_absolute_url())

        settings = SiteSettings.load()
        settings.blog_enabled = False
        settings.save()
        cache.clear()

        response_disabled = self.client.get("/sitemap.xml")
        self.assertNotContains(response_disabled, self.post.get_absolute_url())
        self.assertNotContains(response_disabled, "/blog/")

    def test_static_404_page(self) -> None:
        response = self.client.get("/404.html")
        self.assertEqual(response.status_code, 404)
        self.assertContains(response, "Page Not Found", status_code=404)


class RSSFeedTest(TestCase):
    """Tests for the site-wide RSS feed."""

    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self._override = override_settings(MEDIA_ROOT=self._tmpdir.name)
        self._override.enable()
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
        Photo.objects.create(album=self.album, image=make_test_image("feed.jpg"))

    def tearDown(self) -> None:
        cache.clear()
        self._override.disable()
        self._tmpdir.cleanup()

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
        Photo.objects.create(album=draft, image=make_test_image("draft_feed.jpg"))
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
