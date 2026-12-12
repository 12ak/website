"""
Django settings package.

Import settings based on environment. Defaults to development settings.
"""

import os

environment = os.environ.get("DJANGO_ENV", "development")

if environment == "production":
    from .production import *  # noqa: F403
else:
    from .development import *  # noqa: F403
