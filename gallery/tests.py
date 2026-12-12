from io import StringIO
import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils.datastructures import MultiValueDict

from core.tests import make_test_image

from .admin import BulkPhotoUploadForm
from .distill import get_album_list_pages, get_published_albums
from .models import Album, Photo
from .views import ALBUMS_PER_PAGE


class AlbumModelTest(TestCase):
    def test_slug_auto_generated(self) -> None:
        album = Album.objects.create(title="Summer Vacation")
        self.assertEqual(album.slug, "summer-vacation")

    def test_str_returns_title(self) -> None:
        album = Album.objects.create(title="My Album")
        self.assertEqual(str(album), "My Album")

    def test_ordering_by_created_at_desc(self) -> None:
        album1 = Album.objects.create(title="First Album")
        album2 = Album.objects.create(title="Second Album")
        albums = list(Album.objects.all())
        self.assertEqual(albums[0], album2)
        self.assertEqual(albums[1], album1)

    def test_default_not_published(self) -> None:
        album = Album.objects.create(title="Draft Album")
        self.assertFalse(album.published)

    def test_published_objects_manager(self) -> None:
        Album.objects.create(title="Published Album", published=True)
        Album.objects.create(title="Draft Album", published=False)
        published = list(Album.published_objects.all())
        self.assertEqual(len(published), 1)
        self.assertEqual(published[0].title, "Published Album")


class PhotoModelTest(TestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self._override = override_settings(MEDIA_ROOT=self._tmpdir.name)
        self._override.enable()
        self.album = Album.objects.create(title="Test Album")

    def tearDown(self) -> None:
        self._override.disable()
        self._tmpdir.cleanup()

    def test_str_returns_title_if_set(self) -> None:
        photo = Photo.objects.create(
            album=self.album, title="Sunset", image=make_test_image("test.jpg")
        )
        self.assertEqual(str(photo), "Sunset")

    def test_str_returns_fallback_if_no_title(self) -> None:
        photo = Photo.objects.create(
            album=self.album, image=make_test_image("test.jpg")
        )
        self.assertEqual(str(photo), "Photo in Test Album")

    def test_ordering_by_order_then_uploaded_at(self) -> None:
        photo1 = Photo.objects.create(
            album=self.album, image=make_test_image("test1.jpg"), order=2
        )
        photo2 = Photo.objects.create(
            album=self.album, image=make_test_image("test2.jpg"), order=1
        )
        photo3 = Photo.objects.create(
            album=self.album, image=make_test_image("test3.jpg"), order=1
        )
        photos = list(Photo.objects.all())
        # photo2 and photo3 have same order, so photo3 comes first (newer)
        self.assertEqual(photos[0], photo3)
        self.assertEqual(photos[1], photo2)
        self.assertEqual(photos[2], photo1)

    def test_default_order_is_fifty(self) -> None:
        photo = Photo.objects.create(
            album=self.album, image=make_test_image("test.jpg")
        )
        self.assertEqual(photo.order, 50)


class GalleryViewsTest(TestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self._override = override_settings(MEDIA_ROOT=self._tmpdir.name)
        self._override.enable()
        self.published_album = Album.objects.create(
            title="Published Album", published=True
        )
        self.draft_album = Album.objects.create(title="Draft Album", published=False)
        # Albums need at least one photo to be shown
        Photo.objects.create(
            album=self.published_album, image=make_test_image("pub.jpg")
        )
        Photo.objects.create(album=self.draft_album, image=make_test_image("draft.jpg"))

    def tearDown(self) -> None:
        self._override.disable()
        self._tmpdir.cleanup()

    def test_album_list_shows_published_only(self) -> None:
        response = self.client.get(reverse("gallery:album_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Published Album")
        self.assertNotContains(response, "Draft Album")

    def test_album_detail_view(self) -> None:
        response = self.client.get(
            reverse("gallery:album_detail", args=[self.published_album.slug])
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Published Album")
        self.assertContains(response, "--photo-w:")

    def test_album_detail_404_for_draft(self) -> None:
        response = self.client.get(
            reverse("gallery:album_detail", args=[self.draft_album.slug])
        )
        self.assertEqual(response.status_code, 404)

    def test_album_detail_404_for_nonexistent(self) -> None:
        response = self.client.get(
            reverse("gallery:album_detail", args=["nonexistent"])
        )
        self.assertEqual(response.status_code, 404)

    def test_gallery_static_pagination_and_distill(self) -> None:
        for i in range(ALBUMS_PER_PAGE + 1):
            album = Album.objects.create(title=f"Album {i}", published=True)
            Photo.objects.create(album=album, image=make_test_image(f"a{i}.jpg"))

        self.assertEqual(list(get_album_list_pages()), [(2,)])
        self.assertIn((self.published_album.slug,), list(get_published_albums()))

        page1 = self.client.get(reverse("gallery:album_list"))
        self.assertContains(page1, reverse("gallery:album_list_page", kwargs={"page": 2}))

        page2 = self.client.get(
            reverse("gallery:album_list_page", kwargs={"page": 2})
        )
        self.assertEqual(page2.status_code, 200)
        self.assertContains(page2, reverse("gallery:album_list"))


class GalleryAdminAndCommandsTest(TestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self._override = override_settings(MEDIA_ROOT=self._tmpdir.name)
        self._override.enable()
        self.album = Album.objects.create(title="Cmd Album", published=True)

    def tearDown(self) -> None:
        self._override.disable()
        self._tmpdir.cleanup()

    def test_bulk_upload_form_rejects_non_image(self) -> None:
        bad_file = SimpleUploadedFile("note.txt", b"not an image", content_type="text/plain")
        form = BulkPhotoUploadForm(
            data={"album": str(self.album.pk)},
            files=MultiValueDict({"images": [bad_file]}),
        )
        self.assertFalse(form.is_valid())
        self.assertIn("images", form.errors)

    def test_bulk_upload_form_accepts_valid_image(self) -> None:
        good_file = make_test_image("valid.jpg")
        form = BulkPhotoUploadForm(
            data={"album": str(self.album.pk)},
            files=MultiValueDict({"images": [good_file]}),
        )
        self.assertTrue(form.is_valid())

    def test_generate_webp_variants_and_update_dimensions_commands(self) -> None:
        photo = Photo.objects.create(
            album=self.album, image=make_test_image("cmd.jpg", size=(300, 200))
        )
        # Skip when already present
        out = StringIO()
        call_command("generate_webp_variants", "--gallery-only", stdout=out)
        self.assertIn("Skipped", out.getvalue())

        # Force regenerate
        out2 = StringIO()
        call_command("generate_webp_variants", "--gallery-only", "--force", stdout=out2)
        self.assertIn("Processed: 1", out2.getvalue())

        # Reset dimensions and run update_photo_dimensions
        Photo.objects.filter(pk=photo.pk).update(image_width=0, image_height=0)
        out3 = StringIO()
        call_command("update_photo_dimensions", stdout=out3)
        photo.refresh_from_db()
        self.assertEqual((photo.image_width, photo.image_height), (300, 200))
