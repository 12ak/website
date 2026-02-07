from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django_distill import distill_path

from . import views


def get_home():
    return None


urlpatterns = [
    path("admin/", admin.site.urls),
    distill_path("", views.home, name="home"),
    distill_path("about/", views.about, name="about"),
    distill_path("contact/", views.contact, name="contact"),
    path("gallery/", include("gallery.urls")),
    path("blog/", include("blog.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
