from django.test import TestCase
from django.urls import reverse

from .models import Album, Photo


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
        self.album = Album.objects.create(title="Test Album")

    def test_str_returns_title_if_set(self) -> None:
        photo = Photo.objects.create(album=self.album, title="Sunset", image="test.jpg")
        self.assertEqual(str(photo), "Sunset")

    def test_str_returns_fallback_if_no_title(self) -> None:
        photo = Photo.objects.create(album=self.album, image="test.jpg")
        self.assertEqual(str(photo), "Photo in Test Album")

    def test_ordering_by_order_then_uploaded_at(self) -> None:
        photo1 = Photo.objects.create(album=self.album, image="test1.jpg", order=2)
        photo2 = Photo.objects.create(album=self.album, image="test2.jpg", order=1)
        photo3 = Photo.objects.create(album=self.album, image="test3.jpg", order=1)
        photos = list(Photo.objects.all())
        # photo2 and photo3 have same order, so photo3 comes first (newer)
        self.assertEqual(photos[0], photo3)
        self.assertEqual(photos[1], photo2)
        self.assertEqual(photos[2], photo1)

    def test_default_order_is_fifty(self) -> None:
        photo = Photo.objects.create(album=self.album, image="test.jpg")
        self.assertEqual(photo.order, 50)


class GalleryViewsTest(TestCase):
    def setUp(self) -> None:
        self.published_album = Album.objects.create(
            title="Published Album", published=True
        )
        self.draft_album = Album.objects.create(title="Draft Album", published=False)
        # Albums need at least one photo to be shown
        Photo.objects.create(album=self.published_album, image="test.jpg")
        Photo.objects.create(album=self.draft_album, image="test.jpg")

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
