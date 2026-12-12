"""Custom context processors for the website."""

from typing import Any

from django.conf import settings
from django.http import HttpRequest

from core.models import SiteSettings


def feature_flags(request: HttpRequest) -> dict[str, Any]:
    """Add feature flags and site metadata to template context."""
    site_settings = SiteSettings.load()
    return {
        "blog_enabled": site_settings.blog_enabled,
        "site_url": getattr(settings, "SITE_URL", "https://lukeblackman.com"),
        "google_analytics_id": (
            "" if settings.DEBUG else getattr(settings, "GOOGLE_ANALYTICS_ID", "")
        ),
    }
