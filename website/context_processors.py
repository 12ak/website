"""Custom context processors for the website."""

from django.http import HttpRequest

from core.models import SiteSettings


def feature_flags(request: HttpRequest) -> dict:
    """Add feature flags to template context."""
    site_settings = SiteSettings.load()
    return {
        "blog_enabled": site_settings.blog_enabled,
    }
