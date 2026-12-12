from __future__ import annotations

from django.db import models
from django.db.models import Count, Prefetch
from django.db.models.fields.files import FieldFile
from django.urls import reverse

from core.models import ImageResizeMixin, PublishedModel, SlugMixin, TimeStampedModel
from core.validators import validate_image_extension

PREVIEW_PHOTOS_COUNT = 50


class AlbumManager(models.Manager["Album"]):
    """Manager for Album model with common query methods."""

    def published_with_photos(
        self, homepage_only: bool = False
    ) -> models.QuerySet["Album"]:
        """Return published albums with at least one photo, with preview photos prefetched."""
        qs = self.filter(published=True)
        if homepage_only:
            qs = qs.filter(show_on_homepage=True)
        return (
            qs.annotate(photo_count=Count("photos"))
            .filter(photo_count__gt=0)
            .prefetch_related(
                Prefetch(
                    "photos",
                    queryset=Photo.objects.order_by("order", "-uploaded_at")[
                        :PREVIEW_PHOTOS_COUNT
                    ],
                    to_attr="preview_photos",
                )
            )
            .order_by("order", "-created_at")
        )


class Album(SlugMixin, TimeStampedModel, PublishedModel):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    cover_image = models.ImageField(
        upload_to="gallery/covers/", blank=True, validators=[validate_image_extension]
    )
    order = models.PositiveIntegerField(
        default=50, db_index=True, help_text="Lower numbers appear first"
    )
    show_on_homepage = models.BooleanField(
        default=False, db_index=True, help_text="Show this album on the homepage"
    )

    objects = AlbumManager()  # type: ignore[misc]

    class Meta:
        ordering = ["order", "-created_at"]

    def __str__(self) -> str:
        return self.title

    def get_slug_source(self) -> str:
        return self.title

    def get_absolute_url(self) -> str:
        return reverse("gallery:album_detail", kwargs={"slug": self.slug})


class Photo(ImageResizeMixin, models.Model):
    album = models.ForeignKey(Album, on_delete=models.CASCADE, related_name="photos")
    title = models.CharField(max_length=200, blank=True)
    image = models.ImageField(
        upload_to="gallery/photos/", validators=[validate_image_extension]
    )
    caption = models.TextField(blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    order = models.PositiveIntegerField(
        default=50, db_index=True, help_text="Lower numbers appear first"
    )

    class Meta:
        ordering = ["order", "-uploaded_at"]
        indexes = [
            models.Index(fields=["album", "order", "-uploaded_at"]),
        ]

    def __str__(self) -> str:
        return self.title if self.title else f"Photo in {self.album.title}"

    def get_image_field(self) -> FieldFile:
        return self.image
