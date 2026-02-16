from typing import Any

from django.core.cache import cache
from django.db import models
from django.utils.text import slugify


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
