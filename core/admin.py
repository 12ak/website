from django.contrib import admin

from .models import SiteSettings


@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    list_display = ["__str__", "blog_enabled"]

    def has_add_permission(self, request) -> bool:
        # Only allow one instance
        return not SiteSettings.objects.exists()

    def has_delete_permission(self, request, obj=None) -> bool:
        # Prevent deletion of settings
        return False
