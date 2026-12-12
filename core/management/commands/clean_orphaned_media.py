"""Management command to find and optionally delete unreferenced files in MEDIA_ROOT."""

from pathlib import Path
from typing import Any

from django.conf import settings
from django.core.management.base import BaseCommand, CommandParser

from blog.models import Post, PostImage
from gallery.models import Album, Photo
from pages.models import PagePhoto


def get_referenced_media_paths() -> set[str]:
    """Return relative paths of all media files currently referenced in the database."""
    referenced: set[str] = set()

    for photo in Photo.objects.only(
        "image", "image_webp", "image_thumbnail", "image_medium"
    ):
        for field in (
            photo.image,
            photo.image_webp,
            photo.image_thumbnail,
            photo.image_medium,
        ):
            if field and field.name:
                referenced.add(field.name)

    for page_photo in PagePhoto.objects.only(
        "image", "image_webp", "image_thumbnail", "image_medium"
    ):
        for field in (
            page_photo.image,
            page_photo.image_webp,
            page_photo.image_thumbnail,
            page_photo.image_medium,
        ):
            if field and field.name:
                referenced.add(field.name)

    for album in Album.objects.exclude(cover_image="").only("cover_image"):
        if album.cover_image and album.cover_image.name:
            referenced.add(album.cover_image.name)

    for post in Post.objects.exclude(featured_image="").only("featured_image"):
        if post.featured_image and post.featured_image.name:
            referenced.add(post.featured_image.name)

    for post_image in PostImage.objects.only("image"):
        if post_image.image and post_image.image.name:
            referenced.add(post_image.image.name)

    return referenced


class Command(BaseCommand):
    help = "Find and optionally delete orphaned files in MEDIA_ROOT not referenced by any model"

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument(
            "--delete",
            action="store_true",
            help="Actually delete orphaned files (default is dry-run)",
        )

    def handle(self, *args: Any, **options: Any) -> None:
        do_delete: bool = options["delete"]
        media_root = Path(settings.MEDIA_ROOT)

        if not media_root.exists():
            self.stdout.write("MEDIA_ROOT does not exist; nothing to clean.")
            return

        referenced = get_referenced_media_paths()
        all_files = sorted(
            p.relative_to(media_root).as_posix()
            for p in media_root.rglob("*")
            if p.is_file() and p.name != ".DS_Store"
        )
        orphans = [f for f in all_files if f not in referenced]

        if not orphans:
            self.stdout.write(self.style.SUCCESS("No orphaned media files found."))
            return

        total_bytes = sum((media_root / f).stat().st_size for f in orphans)
        total_mb = total_bytes / (1024 * 1024)

        if not do_delete:
            self.stdout.write(
                self.style.WARNING(
                    f"Dry run: found {len(orphans)} orphaned file(s) ({total_mb:.2f} MB). "
                    "Pass --delete to remove them."
                )
            )
            for rel_path in orphans:
                size_mb = (media_root / rel_path).stat().st_size / (1024 * 1024)
                self.stdout.write(f"  {rel_path} ({size_mb:.2f} MB)")
            return

        deleted = 0
        for rel_path in orphans:
            full_path = media_root / rel_path
            try:
                full_path.unlink()
                deleted += 1
            except OSError as e:
                self.stderr.write(self.style.ERROR(f"Failed to delete {rel_path}: {e}"))

        self.stdout.write(
            self.style.SUCCESS(
                f"Deleted {deleted} orphaned media file(s), reclaiming {total_mb:.2f} MB."
            )
        )
