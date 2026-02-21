from django.contrib import admin
from django.http import HttpRequest
from django.utils.html import format_html

from .models import SiteSettings


class ImagePreviewMixin:
    """Mixin providing image preview functionality for admin."""

    @admin.display(description="Preview")
    def image_preview(self, obj) -> str:
        image = getattr(obj, "image", None)
        if image:
            return format_html(
                '<img src="{}" style="max-height: 100px; max-width: 100px;" />',
                image.url,
            )
        return "-"


@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    list_display = ["__str__", "blog_enabled"]

    def has_add_permission(self, request: HttpRequest) -> bool:
        # Only allow one instance
        return not SiteSettings.objects.exists()

    def has_delete_permission(
        self, request: HttpRequest, obj: SiteSettings | None = None
    ) -> bool:
        # Prevent deletion of settings
        return False
