import logging
import os
from io import BytesIO
from typing import Any

from django.core.cache import cache
from django.core.files.base import ContentFile
from django.db import models
from django.utils.text import slugify
from PIL import Image

logger = logging.getLogger(__name__)


IMAGE_MAX_HEIGHT = 1200

# Responsive image sizes (height-based)
IMAGE_SIZES = {
    "thumbnail": 400,
    "medium": 800,
    "large": 1200,
}


class ImageResizeMixin(models.Model):
    """Mixin for models with image resizing, WebP generation, and dimension tracking."""

    image_width = models.PositiveIntegerField(default=0, editable=False)
    image_height = models.PositiveIntegerField(default=0, editable=False)

    # WebP version of the image
    image_webp = models.ImageField(
        upload_to="gallery/photos/webp/", blank=True, editable=False
    )

    # Responsive image variants (stored as JSON-like paths)
    image_thumbnail = models.ImageField(
        upload_to="gallery/photos/thumbnails/", blank=True, editable=False
    )
    image_medium = models.ImageField(
        upload_to="gallery/photos/medium/", blank=True, editable=False
    )

    class Meta:
        abstract = True

    def get_image_field(self) -> models.ImageField:
        """Override to return the image field."""
        raise NotImplementedError("Subclasses must implement get_image_field()")

    def _resize_image(
        self, img: Image.Image, max_height: int
    ) -> tuple[Image.Image, int, int]:
        """Resize image to max height, maintaining aspect ratio."""
        if img.height > max_height:
            ratio = max_height / img.height
            new_width = int(img.width * ratio)
            img = img.resize((new_width, max_height), Image.LANCZOS)
        return img, img.width, img.height

    def _save_image_variant(
        self,
        img: Image.Image,
        original_name: str,
        suffix: str,
        format: str = "JPEG",
        quality: int = 85,
    ) -> ContentFile:
        """Save an image variant and return ContentFile."""
        buffer = BytesIO()
        # Convert to RGB if saving as JPEG (handles RGBA images)
        if format == "JPEG" and img.mode in ("RGBA", "P"):
            img = img.convert("RGB")
        if format == "WEBP":
            img.save(buffer, format="WEBP", quality=quality, method=6)
        elif format == "JPEG":
            img.save(buffer, format="JPEG", quality=quality, optimize=True)
        else:
            img.save(buffer, format=format)
        buffer.seek(0)

        # Generate new filename
        base_name = os.path.splitext(os.path.basename(original_name))[0]
        ext = "webp" if format == "WEBP" else "jpg"
        new_name = f"{base_name}_{suffix}.{ext}"

        return ContentFile(buffer.read(), name=new_name)

    def save(self, *args: Any, **kwargs: Any) -> None:
        image_field = self.get_image_field()
        if image_field:
            try:
                img = Image.open(image_field)
                original_format = img.format or "JPEG"
                original_name = image_field.name

                # Resize main image if height exceeds max
                if img.height > IMAGE_MAX_HEIGHT:
                    img, _, _ = self._resize_image(img, IMAGE_MAX_HEIGHT)

                    # Save resized image back
                    buffer = BytesIO()
                    if original_format == "JPEG":
                        if img.mode in ("RGBA", "P"):
                            img = img.convert("RGB")
                        img.save(buffer, format=original_format, quality=90)
                    else:
                        img.save(buffer, format=original_format)
                    buffer.seek(0)

                    image_field.save(
                        image_field.name, ContentFile(buffer.read()), save=False
                    )

                    # Reopen to get final dimensions
                    img = Image.open(image_field)

                self.image_width = img.width
                self.image_height = img.height

                # Generate WebP version of full-size image
                webp_content = self._save_image_variant(
                    img, original_name, "full", format="WEBP", quality=85
                )
                self.image_webp.save(webp_content.name, webp_content, save=False)

                # Generate thumbnail (400px height)
                thumb_img, _, _ = self._resize_image(
                    img.copy(), IMAGE_SIZES["thumbnail"]
                )
                thumb_content = self._save_image_variant(
                    thumb_img, original_name, "thumb", format="WEBP", quality=80
                )
                self.image_thumbnail.save(thumb_content.name, thumb_content, save=False)

                # Generate medium size (800px height)
                medium_img, _, _ = self._resize_image(img.copy(), IMAGE_SIZES["medium"])
                medium_content = self._save_image_variant(
                    medium_img, original_name, "medium", format="WEBP", quality=85
                )
                self.image_medium.save(medium_content.name, medium_content, save=False)

            except Exception as e:
                logger.warning(f"Failed to process image: {e}")
        super().save(*args, **kwargs)

    @property
    def srcset(self) -> str:
        """Return srcset attribute value for responsive images."""
        parts = []
        if self.image_thumbnail:
            # Calculate width based on thumbnail height ratio
            thumb_width = (
                int(self.image_width * IMAGE_SIZES["thumbnail"] / self.image_height)
                if self.image_height
                else 400
            )
            parts.append(f"{self.image_thumbnail.url} {thumb_width}w")
        if self.image_medium:
            medium_width = (
                int(self.image_width * IMAGE_SIZES["medium"] / self.image_height)
                if self.image_height
                else 800
            )
            parts.append(f"{self.image_medium.url} {medium_width}w")
        if self.image_webp:
            parts.append(f"{self.image_webp.url} {self.image_width}w")
        return ", ".join(parts)

    @property
    def sizes_attr(self) -> str:
        """Return sizes attribute for responsive images."""
        return "(max-width: 600px) 100vw, (max-width: 1000px) 50vw, 33vw"

    @property
    def aspect_ratio(self) -> float:
        """Return the aspect ratio (width/height) of the image."""
        return self.image_width / self.image_height if self.image_height else 1.5

    @property
    def padding_bottom_percent(self) -> str:
        """Return the padding-bottom percentage for the justified layout."""
        if self.image_width:
            return f"{(self.image_height / self.image_width) * 100:.2f}%"
        return "66.67%"

    @property
    def flex_grow(self) -> int:
        """Return the flex-grow value for the justified layout."""
        if self.image_height:
            return int(self.image_width * 400 / self.image_height)
        return 266

    @property
    def calc_width(self) -> str:
        """Return the calculated width for the justified layout."""
        if self.image_height:
            return f"calc({self.image_width}px*400/{self.image_height})"
        return "calc(800px*400/1200)"

    @property
    def max_width_px(self) -> str:
        """Return max-width value with fallback."""
        if self.image_width:
            return f"{self.image_width}px"
        return "800px"

    @property
    def max_height_px(self) -> str:
        """Return max-height value, capped at 800px."""
        if self.image_height:
            return f"{min(self.image_height, 800)}px"
        return "800px"


class PublishedManager(models.Manager["PublishedModel"]):
    """Manager that returns only published items."""

    def get_queryset(self) -> models.QuerySet["PublishedModel"]:
        return super().get_queryset().filter(published=True)


class PublishedModel(models.Model):
    """Abstract base model for items that can be published/unpublished."""

    published = models.BooleanField(default=False, db_index=True)

    objects = models.Manager()
    published_objects = PublishedManager()

    class Meta:
        abstract = True


class TimeStampedModel(models.Model):
    """Abstract base model with created_at and updated_at timestamps."""

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class SlugMixin(models.Model):
    """Abstract mixin that auto-generates a slug from get_slug_source().

    Handles duplicate slugs by appending a numeric suffix (e.g., 'my-post-2').
    """

    slug = models.SlugField(max_length=200, unique=True, blank=True, db_index=True)

    class Meta:
        abstract = True

    def get_slug_source(self) -> str:
        """Override this method to return the field value to slugify."""
        raise NotImplementedError("Subclasses must implement get_slug_source()")

    def save(self, *args: Any, **kwargs: Any) -> None:
        if not self.slug:
            base_slug = slugify(self.get_slug_source())
            slug = base_slug
            counter = 1
            # Check for existing slugs and add counter suffix if needed
            while self.__class__.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                counter += 1
                slug = f"{base_slug}-{counter}"
            self.slug = slug
        super().save(*args, **kwargs)


class SiteSettings(models.Model):
    """Singleton model for site-wide settings configurable from admin."""

    CACHE_KEY = "site_settings"
    CACHE_TTL = 3600  # 1 hour

    blog_enabled = models.BooleanField(
        default=True, help_text="Enable or disable the blog section of the site."
    )

    class Meta:
        verbose_name = "Site Settings"
        verbose_name_plural = "Site Settings"

    def __str__(self) -> str:
        return "Site Settings"

    def save(self, *args: Any, **kwargs: Any) -> None:
        # Ensure only one instance exists
        self.pk = 1
        super().save(*args, **kwargs)
        # Clear cache when settings change
        cache.delete(self.CACHE_KEY)

    @classmethod
    def load(cls) -> "SiteSettings":
        """Load settings from cache or database, creating default if needed."""
        settings = cache.get(cls.CACHE_KEY)
        if settings is None:
            settings, _ = cls.objects.get_or_create(pk=1)
            cache.set(cls.CACHE_KEY, settings, timeout=cls.CACHE_TTL)
        return settings
