from __future__ import annotations

from django.contrib import admin

from core.admin import ImagePreviewMixin, generate_webp_variants_action

from .models import Page, PagePhoto


class PagePhotoInline(ImagePreviewMixin, admin.TabularInline):  # type: ignore[type-arg]
    model = PagePhoto
    extra = 3
    fields = ["image_preview", "image", "title", "caption", "order"]
    readonly_fields = ["image_preview"]


@admin.register(Page)
class PageAdmin(admin.ModelAdmin):  # type: ignore[type-arg]
    list_display = ["title", "slug", "updated_at"]
    prepopulated_fields = {"slug": ("title",)}
    inlines = [PagePhotoInline]


@admin.register(PagePhoto)
class PagePhotoAdmin(ImagePreviewMixin, admin.ModelAdmin):  # type: ignore[type-arg]
    list_display = ["image_preview", "__str__", "page", "order", "has_webp"]
    list_filter = ["page"]
    list_editable = ["order"]
    readonly_fields = ["image_preview"]
    actions = [generate_webp_variants_action]
