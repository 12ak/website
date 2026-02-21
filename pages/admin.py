from django.contrib import admin
from django.utils.html import format_html

from .models import Page, PagePhoto


class PagePhotoInline(admin.TabularInline):
    model = PagePhoto
    extra = 3
    fields = ["image_preview", "image", "title", "caption", "order"]
    readonly_fields = ["image_preview"]

    def image_preview(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" style="max-height: 100px; max-width: 100px;" />',
                obj.image.url,
            )
        return "-"

    image_preview.short_description = "Preview"


@admin.register(Page)
class PageAdmin(admin.ModelAdmin):
    list_display = ["title", "slug", "updated_at"]
    prepopulated_fields = {"slug": ("title",)}
    inlines = [PagePhotoInline]


@admin.register(PagePhoto)
class PagePhotoAdmin(admin.ModelAdmin):
    list_display = ["image_preview", "__str__", "page", "order"]
    list_filter = ["page"]
    list_editable = ["order"]
    readonly_fields = ["image_preview"]

    def image_preview(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" style="max-height: 100px; max-width: 100px;" />',
                obj.image.url,
            )
        return "-"

    image_preview.short_description = "Preview"
