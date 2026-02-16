from django.contrib import admin
from django.http import HttpRequest

from .models import SiteSettings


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
