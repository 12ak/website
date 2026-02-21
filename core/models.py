import logging
from io import BytesIO
from typing import Any

from django.core.cache import cache
from django.core.files.base import ContentFile
from django.db import models
from django.utils.text import slugify
from PIL import Image

logger = logging.getLogger(__name__)


IMAGE_MAX_HEIGHT = 1200


class ImageResizeMixin(models.Model):
    """Mixin for models with image resizing and dimension tracking."""

    image_width = models.PositiveIntegerField(default=0, editable=False)
    image_height = models.PositiveIntegerField(default=0, editable=False)

    class Meta:
        abstract = True

    def get_image_field(self) -> models.ImageField:
        """Override to return the image field."""
        raise NotImplementedError("Subclasses must implement get_image_field()")

    def save(self, *args: Any, **kwargs: Any) -> None:
        image_field = self.get_image_field()
        if image_field:
            try:
                img = Image.open(image_field)

                # Resize if height exceeds max
                if img.height > IMAGE_MAX_HEIGHT:
                    ratio = IMAGE_MAX_HEIGHT / img.height
                    new_width = int(img.width * ratio)
                    img = img.resize((new_width, IMAGE_MAX_HEIGHT), Image.LANCZOS)

                    # Save resized image back
                    buffer = BytesIO()
                    img_format = img.format or "JPEG"
                    if img_format == "JPEG":
                        img.save(buffer, format=img_format, quality=90)
                    else:
                        img.save(buffer, format=img_format)
                    buffer.seek(0)

                    image_field.save(
                        image_field.name, ContentFile(buffer.read()), save=False
                    )

                    # Reopen to get final dimensions
                    img = Image.open(image_field)

                self.image_width = img.width
                self.image_height = img.height
            except Exception as e:
                logger.warning(f"Failed to process image: {e}")
        super().save(*args, **kwargs)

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
