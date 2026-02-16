from django.db import models
from django.urls import reverse

from blog.models import PublishedManager
from core.models import SlugMixin, TimeStampedModel
from core.validators import validate_image_extension


class Album(SlugMixin, TimeStampedModel):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    cover_image = models.ImageField(
        upload_to="gallery/covers/", blank=True, validators=[validate_image_extension]
    )
    published = models.BooleanField(default=False)

    objects = models.Manager()
    published_objects = PublishedManager()

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return str(self.title)

    def get_slug_source(self) -> str:
        return str(self.title)

    def get_absolute_url(self) -> str:
        return reverse("gallery:album_detail", kwargs={"slug": self.slug})


class Photo(models.Model):
    album = models.ForeignKey(Album, on_delete=models.CASCADE, related_name="photos")
    title = models.CharField(max_length=200, blank=True)
    image = models.ImageField(
        upload_to="gallery/photos/", validators=[validate_image_extension]
    )
    caption = models.TextField(blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    order = models.PositiveIntegerField(
        default=0, help_text="Lower numbers appear first"
    )

    class Meta:
        ordering = ["order", "-uploaded_at"]

    def __str__(self) -> str:
        return str(self.title) if self.title else f"Photo in {self.album.title}"
