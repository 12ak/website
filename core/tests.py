from io import BytesIO, StringIO
from pathlib import Path
import tempfile

from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from PIL import Image

from blog.models import Post
from core.templatetags.markdown_extras import (
    markdownify,
    markdownify_with_photos,
    truncatewords_no_ellipsis,
)
from gallery.models import Album, Photo
from pages.models import Page, PagePhoto

from .models import SiteSettings
from .validators import validate_image_extension


def make_test_image(
    name: str = "test.jpg",
    size: tuple[int, int] = (200, 100),
    color: str = "red",
    exif_orientation: int | None = None,
) -> SimpleUploadedFile:
    """Create a real in-memory JPEG image for tests."""
    buf = BytesIO()
    img = Image.new("RGB", size, color=color)
    save_kwargs: dict[str, object] = {"format": "JPEG"}
    if exif_orientation is not None:
        exif = img.getexif()
        exif[274] = exif_orientation  # Orientation tag
        save_kwargs["exif"] = exif.tobytes()
    img.save(buf, **save_kwargs)  # type: ignore[arg-type]
    return SimpleUploadedFile(name, buf.getvalue(), content_type="image/jpeg")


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
        stored = SiteSettings.objects.first()
        assert stored is not None
        self.assertFalse(stored.blog_enabled)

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


class ImageExtensionValidatorTest(TestCase):
    """Tests for the image extension validator."""

    def test_valid_extensions(self) -> None:
        """Valid image extensions should pass validation."""
        valid_files = ["image.jpg", "photo.jpeg", "pic.png", "anim.gif", "modern.webp"]
        for filename in valid_files:
            try:
                validate_image_extension(SimpleUploadedFile(filename, b""))
            except ValidationError:
                self.fail(f"Validation failed for valid extension: {filename}")

    def test_invalid_extensions(self) -> None:
        """Invalid extensions should raise ValidationError."""
        invalid_files = ["doc.pdf", "script.js", "style.css", "data.txt"]
        for filename in invalid_files:
            with self.assertRaises(ValidationError):
                validate_image_extension(SimpleUploadedFile(filename, b""))

    def test_case_insensitive(self) -> None:
        """Validator should be case-insensitive."""
        try:
            validate_image_extension(SimpleUploadedFile("image.JPG", b""))
            validate_image_extension(SimpleUploadedFile("image.PNG", b""))
        except ValidationError:
            self.fail("Validation failed for uppercase extension")


class ImageResizeMixinTest(TestCase):
    """Tests for ImageResizeMixin resizing, EXIF, WebP, and file cleanup."""

    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self._override = override_settings(MEDIA_ROOT=self._tmpdir.name)
        self._override.enable()
        self.album = Album.objects.create(title="Test Album", published=True)

    def tearDown(self) -> None:
        self._override.disable()
        self._tmpdir.cleanup()

    def _media_files(self) -> set[str]:
        root = Path(self._tmpdir.name)
        return {
            p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()
        }

    def test_oversized_image_is_resized_and_generates_webp_variants(self) -> None:
        photo = Photo.objects.create(
            album=self.album,
            image=make_test_image("tall.jpg", size=(1500, 2400)),
        )
        self.assertEqual(photo.image_height, 1200)
        self.assertEqual(photo.image_width, 750)
        self.assertTrue(bool(photo.image_webp))
        self.assertTrue(bool(photo.image_medium))
        self.assertTrue(bool(photo.image_thumbnail))
        self.assertIn("250w", photo.srcset)
        self.assertIn("500w", photo.srcset)
        self.assertIn("750w", photo.srcset)
        # Exactly 4 files on disk (original resized + 3 WebP variants), zero orphans
        self.assertEqual(len(self._media_files()), 4)

    def test_exif_orientation_is_transposed(self) -> None:
        # 400x200 image with EXIF Orientation=6 (90° CW) becomes 200x400
        photo = Photo.objects.create(
            album=self.album,
            image=make_test_image("rotated.jpg", size=(400, 200), exif_orientation=6),
        )
        self.assertEqual(photo.image_width, 200)
        self.assertEqual(photo.image_height, 400)

    def test_saving_metadata_does_not_create_duplicate_files(self) -> None:
        photo = Photo.objects.create(
            album=self.album,
            image=make_test_image("stable.jpg", size=(600, 900)),
        )
        before_files = self._media_files()
        before_webp = photo.image_webp.name

        photo.title = "Updated Title"
        photo.order = 10
        photo.save()

        self.assertEqual(photo.image_webp.name, before_webp)
        self.assertEqual(self._media_files(), before_files)

    def test_regenerate_variants_cleans_up_previous_files(self) -> None:
        photo = Photo.objects.create(
            album=self.album,
            image=make_test_image("regen.jpg", size=(600, 900)),
        )
        self.assertEqual(len(self._media_files()), 4)

        photo.regenerate_variants()
        self.assertEqual(len(self._media_files()), 4)

    def test_delete_removes_all_files_from_disk(self) -> None:
        photo = Photo.objects.create(
            album=self.album,
            image=make_test_image("delete_me.jpg", size=(600, 900)),
        )
        self.assertEqual(len(self._media_files()), 4)

        photo.delete()
        self.assertEqual(self._media_files(), set())

    def test_small_image_srcset_deduplicates_widths(self) -> None:
        photo = Photo.objects.create(
            album=self.album,
            image=make_test_image("small.jpg", size=(300, 200)),
        )
        # All variants have height <= 200 so width is 300w only once
        self.assertEqual(photo.srcset.count("300w"), 1)


class MarkdownExtrasTest(TestCase):
    """Tests for markdown template filters."""

    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self._override = override_settings(MEDIA_ROOT=self._tmpdir.name)
        self._override.enable()

    def tearDown(self) -> None:
        self._override.disable()
        self._tmpdir.cleanup()

    def test_markdownify(self) -> None:
        self.assertEqual(markdownify(None), "")
        self.assertIn("<strong>bold</strong>", str(markdownify("**bold**")))

    def test_markdownify_with_photos_escapes_alt_and_uses_picture(self) -> None:
        page = Page.objects.create(title="About", slug="about-md", content="")
        PagePhoto.objects.create(
            page=page,
            title='Quote "Test" <tag>',
            image=make_test_image("about.jpg", size=(600, 400)),
        )
        rendered = str(markdownify_with_photos("Hello\n\n[photo:1:50%]\n[photo:9]", page))
        self.assertIn("<picture>", rendered)
        self.assertIn('type="image/webp"', rendered)
        self.assertIn('style="max-width:50%"', rendered)
        self.assertIn("Quote &quot;Test&quot; &lt;tag&gt;", rendered)
        self.assertIn("[photo:9]", rendered)

    def test_truncatewords_no_ellipsis(self) -> None:
        self.assertEqual(truncatewords_no_ellipsis(None, 5), "")
        self.assertEqual(truncatewords_no_ellipsis("one two three four", 2), "one two")
        self.assertEqual(truncatewords_no_ellipsis("one two", 5), "one two")
        self.assertEqual(truncatewords_no_ellipsis("one two", "bad"), "one two")


class CleanOrphanedMediaCommandTest(TestCase):
    """Tests for the clean_orphaned_media management command."""

    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self._override = override_settings(MEDIA_ROOT=self._tmpdir.name)
        self._override.enable()

    def tearDown(self) -> None:
        self._override.disable()
        self._tmpdir.cleanup()

    def test_dry_run_and_delete(self) -> None:
        album = Album.objects.create(title="Album", published=True)
        Photo.objects.create(album=album, image=make_test_image("kept.jpg"))

        orphan = Path(self._tmpdir.name) / "gallery" / "photos" / "orphan.jpg"
        orphan.parent.mkdir(parents=True, exist_ok=True)
        orphan.write_bytes(b"orphaned-data")

        stdout = StringIO()
        call_command("clean_orphaned_media", stdout=stdout)
        self.assertIn("Dry run", stdout.getvalue())
        self.assertTrue(orphan.exists())

        stdout2 = StringIO()
        call_command("clean_orphaned_media", "--delete", stdout=stdout2)
        self.assertIn("Deleted 1 orphaned", stdout2.getvalue())
        self.assertFalse(orphan.exists())
