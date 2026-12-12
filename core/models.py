import logging
import os
from io import BytesIO
from typing import Any, TypeVar

from django.core.cache import cache
from django.core.files.base import ContentFile
from django.db import models
from django.db.models.fields.files import FieldFile
from django.utils.text import slugify
from PIL import Image, ImageOps

logger = logging.getLogger(__name__)


IMAGE_MAX_HEIGHT = 1200

# Responsive image sizes (height-based)
IMAGE_SIZES = {
    "thumbnail": 400,
    "medium": 800,
    "large": 1200,
}


def delete_image_files_on_delete(
    sender: type[models.Model], instance: "ImageResizeMixin", **kwargs: Any
) -> None:
    """Delete image and generated WebP variant files when a model instance is deleted."""
    storage = instance.get_image_field().storage
    for field in (
        instance.get_image_field(),
        instance.image_webp,
        instance.image_thumbnail,
        instance.image_medium,
    ):
        if field and field.name:
            try:
                storage.delete(field.name)
            except Exception as e:
                logger.warning(f"Failed to delete image file {field.name}: {e}")


class ImageResizeMixin(models.Model):
    """Mixin for models with image resizing, WebP generation, and dimension tracking."""

    image_width = models.PositiveIntegerField(default=0, editable=False)
    image_height = models.PositiveIntegerField(default=0, editable=False)

    # WebP version of the image
    image_webp = models.ImageField(
        upload_to="gallery/photos/webp/", blank=True, editable=False
    )

    # Responsive image variants
    image_thumbnail = models.ImageField(
        upload_to="gallery/photos/thumbnails/", blank=True, editable=False
    )
    image_medium = models.ImageField(
        upload_to="gallery/photos/medium/", blank=True, editable=False
    )

    class Meta:
        abstract = True

    def get_image_field(self) -> FieldFile:
        """Override to return the image field."""
        raise NotImplementedError("Subclasses must implement get_image_field()")

    def _resize_image(
        self, img: Image.Image, max_height: int
    ) -> tuple[Image.Image, int, int]:
        """Resize image to max height, maintaining aspect ratio."""
        if img.height > max_height:
            ratio = max_height / img.height
            new_width = int(img.width * ratio)
            img = img.resize((new_width, max_height), Image.Resampling.LANCZOS)
        return img, img.width, img.height

    def _save_image_variant(
        self,
        img: Image.Image,
        original_name: str,
        suffix: str,
        format: str = "JPEG",
        quality: int = 85,
    ) -> ContentFile[bytes]:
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

    def _get_existing_file_names(self) -> dict[str, str]:
        """Fetch stored file names from DB for an existing instance."""
        if not self.pk:
            return {}
        image_field_name = self.get_image_field().field.name
        row = (
            self.__class__._default_manager.filter(pk=self.pk)
            .values(
                image_field_name,
                "image_webp",
                "image_thumbnail",
                "image_medium",
            )
            .first()
        )
        if not row:
            return {}
        return {
            "image": row.get(image_field_name) or "",
            "image_webp": row.get("image_webp") or "",
            "image_thumbnail": row.get("image_thumbnail") or "",
            "image_medium": row.get("image_medium") or "",
        }

    def regenerate_variants(self) -> None:
        """Force regeneration of resized image and WebP variants, cleaning old files."""
        self.save(force_image_processing=True)

    def save(
        self, *args: Any, force_image_processing: bool = False, **kwargs: Any
    ) -> None:
        update_fields = kwargs.get("update_fields")
        image_field = self.get_image_field()
        image_field_name = image_field.field.name

        # Skip image processing when update_fields explicitly excludes the image field
        if (
            not force_image_processing
            and update_fields is not None
            and image_field_name not in update_fields
        ):
            super().save(*args, **kwargs)
            return

        old_files = self._get_existing_file_names()
        files_to_delete: list[str] = []

        if image_field and image_field.name:
            image_changed = (
                not getattr(image_field, "_committed", True)
                or old_files.get("image", "") != image_field.name
            )
            missing_variants = not (
                self.image_webp
                and self.image_thumbnail
                and self.image_medium
                and self.image_width
                and self.image_height
            )

            if force_image_processing or image_changed or missing_variants:
                old_image_name = old_files.get("image", "")
                old_variant_names = [
                    old_files.get("image_webp", ""),
                    old_files.get("image_thumbnail", ""),
                    old_files.get("image_medium", ""),
                ]
                try:
                    with Image.open(image_field) as raw_img:
                        original_format = raw_img.format or "JPEG"
                        original_name = image_field.name
                        img = ImageOps.exif_transpose(raw_img)
                        orientation_changed = img is not raw_img

                        # Resize main image if height exceeds max or EXIF orientation changed
                        if img.height > IMAGE_MAX_HEIGHT or orientation_changed:
                            img, _, _ = self._resize_image(img, IMAGE_MAX_HEIGHT)

                            buffer = BytesIO()
                            if original_format == "JPEG":
                                if img.mode in ("RGBA", "P"):
                                    img = img.convert("RGB")
                                img.save(
                                    buffer,
                                    format=original_format,
                                    quality=90,
                                    optimize=True,
                                )
                            else:
                                img.save(buffer, format=original_format)
                            buffer.seek(0)

                            base_filename = os.path.basename(original_name)
                            image_field.save(
                                base_filename,
                                ContentFile(buffer.read()),
                                save=False,
                            )

                        self.image_width = img.width
                        self.image_height = img.height

                        # Generate WebP version of full-size image
                        webp_content = self._save_image_variant(
                            img, original_name, "full", format="WEBP", quality=85
                        )
                        self.image_webp.save(
                            webp_content.name, webp_content, save=False
                        )

                        # Generate thumbnail (400px height)
                        thumb_img, _, _ = self._resize_image(
                            img.copy(), IMAGE_SIZES["thumbnail"]
                        )
                        thumb_content = self._save_image_variant(
                            thumb_img, original_name, "thumb", format="WEBP", quality=80
                        )
                        self.image_thumbnail.save(
                            thumb_content.name, thumb_content, save=False
                        )

                        # Generate medium size (800px height)
                        medium_img, _, _ = self._resize_image(
                            img.copy(), IMAGE_SIZES["medium"]
                        )
                        medium_content = self._save_image_variant(
                            medium_img,
                            original_name,
                            "medium",
                            format="WEBP",
                            quality=85,
                        )
                        self.image_medium.save(
                            medium_content.name, medium_content, save=False
                        )

                    # Schedule obsolete files for deletion after DB save succeeds
                    current_names = {
                        image_field.name,
                        self.image_webp.name,
                        self.image_thumbnail.name,
                        self.image_medium.name,
                    }
                    for candidate in [old_image_name, *old_variant_names]:
                        if candidate and candidate not in current_names:
                            files_to_delete.append(candidate)

                except Exception as e:
                    logger.warning(f"Failed to process image: {e}")

        super().save(*args, **kwargs)

        if files_to_delete:
            storage = image_field.storage
            for file_name in files_to_delete:
                try:
                    storage.delete(file_name)
                except Exception as e:
                    logger.warning(f"Failed to delete old image {file_name}: {e}")

    @property
    def full_image_url(self) -> str:
        """Return WebP full image URL if available, otherwise original image URL."""
        if self.image_webp:
            return str(self.image_webp.url)
        return str(self.get_image_field().url)

    @property
    def srcset(self) -> str:
        """Return srcset attribute value for responsive images."""
        parts: list[str] = []
        seen_widths: set[int] = set()
        if self.image_thumbnail:
            thumb_height = (
                min(self.image_height, IMAGE_SIZES["thumbnail"])
                if self.image_height
                else IMAGE_SIZES["thumbnail"]
            )
            thumb_width = (
                int(self.image_width * thumb_height / self.image_height)
                if self.image_height
                else 400
            )
            parts.append(f"{self.image_thumbnail.url} {thumb_width}w")
            seen_widths.add(thumb_width)
        if self.image_medium:
            medium_height = (
                min(self.image_height, IMAGE_SIZES["medium"])
                if self.image_height
                else IMAGE_SIZES["medium"]
            )
            medium_width = (
                int(self.image_width * medium_height / self.image_height)
                if self.image_height
                else 800
            )
            if medium_width not in seen_widths:
                parts.append(f"{self.image_medium.url} {medium_width}w")
                seen_widths.add(medium_width)
        if self.image_webp:
            full_width = self.image_width or 1200
            if full_width not in seen_widths:
                parts.append(f"{self.image_webp.url} {full_width}w")
        return ", ".join(parts)

    @property
    def sizes_attr(self) -> str:
        """Return sizes attribute for responsive images."""
        return "(max-width: 600px) 100vw, (max-width: 1000px) 50vw, 33vw"

    @property
    def preview_sizes_attr(self) -> str:
        """Return sizes attribute for 320px-tall horizontal album preview strips."""
        if self.image_width and self.image_height:
            preview_width = int(self.image_width * 320 / self.image_height)
            return f"{preview_width}px"
        return "480px"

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


_PublishedT = TypeVar("_PublishedT", bound="PublishedModel")


class PublishedManager(models.Manager[_PublishedT]):
    """Manager that returns only published items."""

    def get_queryset(self) -> models.QuerySet[_PublishedT]:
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
            while (
                self.__class__._default_manager.filter(slug=slug)
                .exclude(pk=self.pk)
                .exists()
            ):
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
