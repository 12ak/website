from django import forms
from django.contrib import admin, messages
from django.db.models import Count, QuerySet
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.urls import path, reverse

from core.admin import ImagePreviewMixin

from .models import Album, Photo


@admin.action(description="Generate WebP variants for selected photos")
def generate_webp_variants(
    modeladmin: admin.ModelAdmin, request: HttpRequest, queryset: QuerySet[Photo]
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


class PhotoInline(ImagePreviewMixin, admin.TabularInline):
    model = Photo
    extra = 3
    fields = ["image_preview", "image", "title", "caption", "order"]
    readonly_fields = ["image_preview"]


class MultipleFileInput(forms.FileInput):
    allow_multiple_selected = True


class MultipleFileField(forms.FileField):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("widget", MultipleFileInput())
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        single_file_clean = super().clean
        if isinstance(data, (list, tuple)):
            result = [single_file_clean(d, initial) for d in data]
        else:
            result = [single_file_clean(data, initial)]
        return result


class BulkPhotoUploadForm(forms.Form):
    album = forms.ModelChoiceField(queryset=Album.objects.all())
    images = MultipleFileField(help_text="Select multiple images to upload")


@admin.action(description="Generate WebP variants for all photos in selected albums")
def generate_album_webp_variants(
    modeladmin: admin.ModelAdmin, request: HttpRequest, queryset: QuerySet[Album]
) -> None:
    """Generate WebP variants for all photos in selected albums."""
    processed = 0
    errors = 0

    for album in queryset:
        for photo in album.photos.all():
            try:
                photo.save()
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


@admin.register(Album)
class AlbumAdmin(admin.ModelAdmin):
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

    def get_queryset(self, request: HttpRequest):
        return super().get_queryset(request).annotate(_photo_count=Count("photos"))

    @admin.display(description="Photos", ordering="_photo_count")
    def photo_count(self, obj: Album) -> int:
        return obj._photo_count

    def get_urls(self):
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
class PhotoAdmin(ImagePreviewMixin, admin.ModelAdmin):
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
    actions = [generate_webp_variants]

    @admin.display(description="WebP", boolean=True)
    def has_webp(self, obj: Photo) -> bool:
        """Show whether WebP variants have been generated."""
        return bool(obj.image_webp and obj.image_thumbnail and obj.image_medium)
