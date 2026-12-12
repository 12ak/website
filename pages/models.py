from django.db import models
from django.db.models.fields.files import FieldFile
from django.urls import reverse

from core.models import ImageResizeMixin, TimeStampedModel
from core.validators import validate_image_extension


class Page(TimeStampedModel):
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True, db_index=True)
    content = models.TextField()

    def __str__(self) -> str:
        return self.title

    def get_absolute_url(self) -> str:
        return reverse("page_detail", kwargs={"slug": self.slug})


class PagePhoto(ImageResizeMixin, models.Model):
    page = models.ForeignKey(Page, on_delete=models.CASCADE, related_name="photos")
    title = models.CharField(max_length=200, blank=True)
    image = models.ImageField(
        upload_to="pages/photos/", validators=[validate_image_extension]
    )
    caption = models.TextField(blank=True)
    order = models.PositiveIntegerField(
        default=50, db_index=True, help_text="Lower numbers appear first"
    )

    class Meta:
        ordering = ["order"]

    def __str__(self) -> str:
        return self.title if self.title else f"Photo on {self.page.title}"

    def get_image_field(self) -> FieldFile:
        return self.image
