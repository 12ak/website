from __future__ import annotations

from typing import Any

from django import forms
from django.contrib import admin, messages
from django.db.models import Count, QuerySet
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.urls import URLPattern, path, reverse

from core.admin import (
    ImagePreviewMixin,
    generate_webp_variants_action,
    regenerate_photos_webp,
)
from core.validators import validate_image_extension

from .models import Album, Photo


class PhotoInline(ImagePreviewMixin, admin.TabularInline):  # type: ignore[type-arg]
    model = Photo
    extra = 3
    fields = ["image_preview", "image", "title", "caption", "order"]
    readonly_fields = ["image_preview"]


class MultipleImageInput(forms.FileInput):
    allow_multiple_selected = True


class MultipleImageField(forms.ImageField):
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        kwargs.setdefault("widget", MultipleImageInput(attrs={"accept": "image/*"}))
        validators = list(kwargs.get("validators", []))
        if validate_image_extension not in validators:
            validators.append(validate_image_extension)
        kwargs["validators"] = validators
        super().__init__(*args, **kwargs)

    def clean(self, data: Any, initial: Any = None) -> list[Any]:
        single_file_clean = super().clean
        if isinstance(data, (list, tuple)):
            return [single_file_clean(d, initial) for d in data]
        return [single_file_clean(data, initial)]


class BulkPhotoUploadForm(forms.Form):
    album = forms.ModelChoiceField(queryset=Album.objects.all())
    images = MultipleImageField(help_text="Select multiple images to upload")


@admin.action(description="Generate WebP variants for all photos in selected albums")
def generate_album_webp_variants(
    modeladmin: admin.ModelAdmin[Any], request: HttpRequest, queryset: QuerySet[Album]
) -> None:
    """Generate WebP variants for all photos in selected albums."""
    photos = (photo for album in queryset.prefetch_related("photos") for photo in album.photos.all())
    regenerate_photos_webp(modeladmin, request, photos)


@admin.register(Album)
class AlbumAdmin(admin.ModelAdmin):  # type: ignore[type-arg]
    list_display = [
        "title",
        "order",
        "show_on_homepage",
        "published",
        "created_at",
        "photo_count",
    ]
    list_filter = ["published", "show_on_homepage"]
    list_editable = ["order", "show_on_homepage"]
    prepopulated_fields = {"slug": ("title",)}
    inlines = [PhotoInline]
    change_list_template = "admin/gallery/album_changelist.html"
    actions = [generate_album_webp_variants]

    def get_queryset(self, request: HttpRequest) -> QuerySet[Album]:
        return super().get_queryset(request).annotate(_photo_count=Count("photos"))

    @admin.display(description="Photos", ordering="_photo_count")
    def photo_count(self, obj: Any) -> int:
        return int(obj._photo_count)

    def get_urls(self) -> list[URLPattern]:
        urls = super().get_urls()
        custom_urls = [
            path(
                "bulk-upload/",
                self.admin_site.admin_view(self.bulk_upload_view),
                name="gallery_album_bulk_upload",
            ),
        ]
        return custom_urls + urls

    def bulk_upload_view(self, request: HttpRequest) -> HttpResponse:
        if request.method == "POST":
            form = BulkPhotoUploadForm(request.POST, request.FILES)
            if form.is_valid():
                album = form.cleaned_data["album"]
                images = form.cleaned_data["images"]
                count = 0
                for f in images:
                    if f:
                        Photo.objects.create(album=album, image=f)
                        count += 1
                messages.success(
                    request, f"Successfully uploaded {count} photos to {album.title}."
                )
                return redirect(reverse("admin:gallery_album_changelist"))
        else:
            form = BulkPhotoUploadForm()

        context = {
            **self.admin_site.each_context(request),
            "form": form,
            "title": "Bulk Upload Photos",
            "opts": self.model._meta,
        }
        return render(request, "admin/gallery/bulk_upload.html", context)


@admin.register(Photo)
class PhotoAdmin(ImagePreviewMixin, admin.ModelAdmin):  # type: ignore[type-arg]
    list_display = [
        "image_preview",
        "__str__",
        "album",
        "order",
        "uploaded_at",
        "has_webp",
    ]
    list_filter = ["album"]
    list_editable = ["order"]
    readonly_fields = ["image_preview"]
    actions = [generate_webp_variants_action]
