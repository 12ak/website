from django.contrib import admin, messages
from django.db.models import QuerySet
from django.http import HttpRequest

from core.admin import ImagePreviewMixin

from .models import Page, PagePhoto


@admin.action(description="Generate WebP variants for selected photos")
def generate_webp_variants(
    modeladmin: admin.ModelAdmin, request: HttpRequest, queryset: QuerySet[PagePhoto]
) -> None:
    """Generate WebP variants (thumbnail, medium, full) for selected photos."""
    processed = 0
    errors = 0

    for photo in queryset:
        try:
            photo.save()  # Triggers ImageResizeMixin to generate variants
            processed += 1
        except Exception as e:
            errors += 1
            modeladmin.message_user(
                request,
                f"Error processing {photo}: {e}",
                messages.ERROR,
            )

    if processed:
        modeladmin.message_user(
            request,
            f"Successfully generated WebP variants for {processed} photo(s).",
            messages.SUCCESS,
        )
    if errors:
        modeladmin.message_user(
            request,
            f"Failed to process {errors} photo(s).",
            messages.WARNING,
        )


class PagePhotoInline(ImagePreviewMixin, admin.TabularInline):
    model = PagePhoto
    extra = 3
    fields = ["image_preview", "image", "title", "caption", "order"]
    readonly_fields = ["image_preview"]


@admin.register(Page)
class PageAdmin(admin.ModelAdmin):
    list_display = ["title", "slug", "updated_at"]
    prepopulated_fields = {"slug": ("title",)}
    inlines = [PagePhotoInline]


@admin.register(PagePhoto)
class PagePhotoAdmin(ImagePreviewMixin, admin.ModelAdmin):
    list_display = ["image_preview", "__str__", "page", "order", "has_webp"]
    list_filter = ["page"]
    list_editable = ["order"]
    readonly_fields = ["image_preview"]
    actions = [generate_webp_variants]

    @admin.display(description="WebP", boolean=True)
    def has_webp(self, obj: PagePhoto) -> bool:
        """Show whether WebP variants have been generated."""
        return bool(obj.image_webp and obj.image_thumbnail and obj.image_medium)
