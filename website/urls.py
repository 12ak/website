from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django_distill import distill_path

from . import views
from .distill import get_all_pages, get_feed
from .feeds import SiteFeed

urlpatterns = [
    path("admin/", admin.site.urls),
    distill_path("", views.home, name="home"),
    distill_path("feed/", SiteFeed(), name="feed", distill_func=get_feed),
    distill_path(
        "robots.txt",
        views.robots_txt,
        name="robots_txt",
        distill_file="robots.txt",
    ),
    distill_path(
        "sitemap.xml",
        views.sitemap_xml,
        name="sitemap_xml",
        distill_file="sitemap.xml",
    ),
    distill_path(
        "404.html",
        views.error_404_page,
        name="error_404_page",
        distill_file="404.html",
        distill_status_codes=(404,),
    ),
    path("gallery/", include("gallery.urls")),
    path("blog/", include("blog.urls")),
    # Page detail must come LAST as it catches all /<slug>/ patterns
    distill_path(
        "<slug:slug>/",
        views.page_detail,
        name="page_detail",
        distill_func=get_all_pages,
    ),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
