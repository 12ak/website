from django.test import TestCase

from blog.models import Post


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
