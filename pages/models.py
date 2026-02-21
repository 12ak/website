from typing import Any

from django.db import models
from django.urls import reverse

from core.models import TimeStampedModel
from core.validators import validate_image_extension


class Page(TimeStampedModel):
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True, db_index=True)
    content = models.TextField()

    def __str__(self) -> str:
        return str(self.title)

    def get_absolute_url(self) -> str:
        return reverse("page_detail", kwargs={"slug": self.slug})


class PagePhoto(models.Model):
    page = models.ForeignKey(Page, on_delete=models.CASCADE, related_name="photos")
    title = models.CharField(max_length=200, blank=True)
    image = models.ImageField(
        upload_to="pages/photos/", validators=[validate_image_extension]
    )
    image_width = models.PositiveIntegerField(default=0, editable=False)
    image_height = models.PositiveIntegerField(default=0, editable=False)
    caption = models.TextField(blank=True)
    order = models.PositiveIntegerField(
        default=50, help_text="Lower numbers appear first"
    )

    class Meta:
        ordering = ["order"]

    def __str__(self) -> str:
        return str(self.title) if self.title else f"Photo on {self.page.title}"

    def save(self, *args: Any, **kwargs: Any) -> None:
        # Resize image if over 800px height and update dimensions
        if self.image:
            try:
                from io import BytesIO

                from PIL import Image

                img = Image.open(self.image)

                # Resize if height exceeds 1200px
                max_height = 1200
                if img.height > max_height:
                    ratio = max_height / img.height
                    new_width = int(img.width * ratio)
                    img = img.resize((new_width, max_height), Image.LANCZOS)

                    # Save resized image back
                    buffer = BytesIO()
                    img_format = img.format or "JPEG"
                    if img_format == "JPEG":
                        img.save(buffer, format=img_format, quality=90)
                    else:
                        img.save(buffer, format=img_format)
                    buffer.seek(0)

                    from django.core.files.base import ContentFile

                    self.image.save(
                        self.image.name, ContentFile(buffer.read()), save=False
                    )

                    # Reopen to get final dimensions
                    img = Image.open(self.image)

                self.image_width = img.width
                self.image_height = img.height
            except Exception:
                pass
        super().save(*args, **kwargs)

    @property
    def aspect_ratio(self) -> float:
        """Return the aspect ratio (width/height) of the image."""
        if self.image_height and self.image_height > 0:
            return self.image_width / self.image_height
        return 1.5  # Default aspect ratio

    @property
    def padding_bottom_percent(self) -> str:
        """Return the padding-bottom percentage for the justified layout."""
        if self.image_width and self.image_width > 0:
            return f"{(self.image_height / self.image_width) * 100:.2f}%"
        return "66.67%"  # Default for landscape

    @property
    def flex_grow(self) -> int:
        """Return the flex-grow value for the justified layout."""
        if self.image_height and self.image_height > 0:
            return int(self.image_width * 400 / self.image_height)
        return 266  # Default

    @property
    def calc_width(self) -> str:
        """Return the calculated width for the justified layout."""
        if self.image_height and self.image_height > 0:
            return f"calc({self.image_width}px*400/{self.image_height})"
        return "calc(800px*400/1200)"

    @property
    def max_width_px(self) -> str:
        """Return max-width value with fallback."""
        if self.image_width and self.image_width > 0:
            return f"{self.image_width}px"
        return "800px"

    @property
    def max_height_px(self) -> str:
        """Return max-height value, capped at 800px."""
        if self.image_height and self.image_height > 0:
            return f"{min(self.image_height, 800)}px"
        return "800px"
