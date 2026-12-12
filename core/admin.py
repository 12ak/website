from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from django.contrib import admin, messages
from django.http import HttpRequest
from django.utils.html import format_html

from .models import ImageResizeMixin, SiteSettings


def regenerate_photos_webp(
    modeladmin: admin.ModelAdmin[Any],
    request: HttpRequest,
    photos: Iterable[ImageResizeMixin],
) -> None:
    """Regenerate WebP variants for an iterable of ImageResizeMixin instances."""
    processed = 0
    errors = 0

    for photo in photos:
        try:
            photo.regenerate_variants()
            processed += 1
        except (OSError, ValueError) as e:
            errors += 1
            modeladmin.message_user(
                request,
                f"Error processing {photo}: {e}",
                messages.ERROR,
            )

    if processed:
        modeladmin.message_user(
            request,
            f"Successfully generated WebP variants for {processed} photo(s).",
            messages.SUCCESS,
        )
    if errors:
        modeladmin.message_user(
            request,
            f"Failed to process {errors} photo(s).",
            messages.WARNING,
        )


@admin.action(description="Generate WebP variants for selected photos")
def generate_webp_variants_action(
    modeladmin: admin.ModelAdmin[Any],
    request: HttpRequest,
    queryset: Iterable[ImageResizeMixin],
) -> None:
    """Shared admin action to generate WebP variants for selected photos."""
    regenerate_photos_webp(modeladmin, request, queryset)


class ImagePreviewMixin:
    """Mixin providing image preview and WebP status functionality for admin."""

    @admin.display(description="Preview")
    def image_preview(self, obj: Any) -> str:
        image = getattr(obj, "image", None)
        if image:
            return format_html(
                '<img src="{}" style="max-height: 100px; max-width: 100px;" />',
                image.url,
            )
        return "-"

    @admin.display(description="WebP", boolean=True)
    def has_webp(self, obj: ImageResizeMixin) -> bool:
        """Show whether WebP variants have been generated."""
        return bool(obj.image_webp and obj.image_thumbnail and obj.image_medium)


@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):  # type: ignore[type-arg]
    list_display = ["__str__", "blog_enabled"]

    def has_add_permission(self, request: HttpRequest) -> bool:
        # Only allow one instance
        return not SiteSettings.objects.exists()

    def has_delete_permission(
        self, request: HttpRequest, obj: SiteSettings | None = None
    ) -> bool:
        # Prevent deletion of settings
        return False
