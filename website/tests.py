from django.core.cache import cache
from django.test import TestCase

from blog.models import Post
from core.models import SiteSettings
from gallery.models import Album, Photo
from pages.models import Page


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
        album = Album.objects.create(title="Test Album", published=True)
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
