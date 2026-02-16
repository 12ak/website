from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.test import TestCase

from blog.models import Post

from .models import SiteSettings
from .validators import validate_image_extension


class SlugMixinTest(TestCase):
    """Tests for SlugMixin using Post model (which allows duplicate titles)."""

    def test_slug_auto_generated(self) -> None:
        """Slug should be auto-generated from get_slug_source."""
        post = Post.objects.create(title="Test Post", content="Content")
        self.assertEqual(post.slug, "test-post")

    def test_slug_handles_special_characters(self) -> None:
        """Slug should handle special characters properly."""
        post = Post.objects.create(title="Hello & World!", content="Content")
        self.assertEqual(post.slug, "hello-world")

    def test_slug_not_regenerated_on_update(self) -> None:
        """Slug should not change when updating other fields."""
        post = Post.objects.create(title="Original Title", content="Content")
        original_slug = post.slug

        post.title = "Updated Title"
        post.save()

        self.assertEqual(post.slug, original_slug)

    def test_duplicate_slug_gets_suffix(self) -> None:
        """Duplicate slugs should get a numeric suffix."""
        post1 = Post.objects.create(title="Same Title", content="Content 1")
        self.assertEqual(post1.slug, "same-title")

        post2 = Post.objects.create(title="Same Title", content="Content 2")
        self.assertEqual(post2.slug, "same-title-2")

        post3 = Post.objects.create(title="Same Title", content="Content 3")
        self.assertEqual(post3.slug, "same-title-3")

    def test_custom_slug_preserved(self) -> None:
        """Manually set slug should be preserved."""
        post = Post.objects.create(
            title="Test Post", content="Content", slug="custom-slug"
        )
        self.assertEqual(post.slug, "custom-slug")


class TimeStampedModelTest(TestCase):
    """Tests for TimeStampedModel using Post model."""

    def test_created_at_set_on_create(self) -> None:
        """created_at should be set automatically on creation."""
        post = Post.objects.create(title="Test", content="Content")
        self.assertIsNotNone(post.created_at)

    def test_updated_at_set_on_create(self) -> None:
        """updated_at should be set automatically on creation."""
        post = Post.objects.create(title="Test", content="Content")
        self.assertIsNotNone(post.updated_at)

    def test_updated_at_changes_on_save(self) -> None:
        """updated_at should change on each save."""
        post = Post.objects.create(title="Test", content="Content")
        original_updated_at = post.updated_at

        post.title = "Updated"
        post.save()

        # Refresh from database to get actual stored value
        post.refresh_from_db()
        self.assertGreaterEqual(post.updated_at, original_updated_at)


class SiteSettingsTest(TestCase):
    """Tests for SiteSettings singleton model."""

    def setUp(self) -> None:
        cache.clear()

    def tearDown(self) -> None:
        cache.clear()

    def test_load_creates_default_settings(self) -> None:
        """SiteSettings.load() should create default settings if none exist."""
        SiteSettings.objects.all().delete()
        settings = SiteSettings.load()
        self.assertIsNotNone(settings)
        self.assertTrue(settings.blog_enabled)

    def test_load_returns_existing_settings(self) -> None:
        """SiteSettings.load() should return existing settings."""
        SiteSettings.objects.all().delete()
        SiteSettings.objects.create(pk=1, blog_enabled=False)
        settings = SiteSettings.load()
        self.assertFalse(settings.blog_enabled)

    def test_singleton_enforcement(self) -> None:
        """Only one SiteSettings instance should exist."""
        SiteSettings.objects.all().delete()
        settings1 = SiteSettings(blog_enabled=True)
        settings1.save()
        settings2 = SiteSettings(blog_enabled=False)
        settings2.save()

        self.assertEqual(SiteSettings.objects.count(), 1)
        self.assertFalse(SiteSettings.objects.first().blog_enabled)

    def test_save_clears_cache(self) -> None:
        """Saving settings should clear the cache."""
        settings = SiteSettings.load()
        cache.set(SiteSettings.CACHE_KEY, settings)
        self.assertIsNotNone(cache.get(SiteSettings.CACHE_KEY))

        settings.blog_enabled = False
        settings.save()
        self.assertIsNone(cache.get(SiteSettings.CACHE_KEY))

    def test_load_uses_cache(self) -> None:
        """SiteSettings.load() should use cached value."""
        settings = SiteSettings.load()
        settings.blog_enabled = True
        settings.save()
        cache.clear()

        # Load once to populate cache
        SiteSettings.load()

        # Modify database directly
        SiteSettings.objects.filter(pk=1).update(blog_enabled=False)

        # Load should return cached value (still True)
        cached_settings = SiteSettings.load()
        self.assertTrue(cached_settings.blog_enabled)

    def test_str_representation(self) -> None:
        """SiteSettings should have correct string representation."""
        settings = SiteSettings.load()
        self.assertEqual(str(settings), "Site Settings")


class MockFile:
    """Mock file object for testing validators."""

    def __init__(self, name: str) -> None:
        self.name = name


class ImageExtensionValidatorTest(TestCase):
    """Tests for the image extension validator."""

    def test_valid_extensions(self) -> None:
        """Valid image extensions should pass validation."""
        valid_files = ["image.jpg", "photo.jpeg", "pic.png", "anim.gif", "modern.webp"]
        for filename in valid_files:
            try:
                validate_image_extension(MockFile(filename))
            except ValidationError:
                self.fail(f"Validation failed for valid extension: {filename}")

    def test_invalid_extensions(self) -> None:
        """Invalid extensions should raise ValidationError."""
        invalid_files = ["doc.pdf", "script.js", "style.css", "data.txt"]
        for filename in invalid_files:
            with self.assertRaises(ValidationError):
                validate_image_extension(MockFile(filename))

    def test_case_insensitive(self) -> None:
        """Validator should be case-insensitive."""
        try:
            validate_image_extension(MockFile("image.JPG"))
            validate_image_extension(MockFile("image.PNG"))
        except ValidationError:
            self.fail("Validation failed for uppercase extension")
