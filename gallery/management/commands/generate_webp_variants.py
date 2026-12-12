from django.core.management.base import BaseCommand, CommandParser

from gallery.models import Photo
from pages.models import PagePhoto


class Command(BaseCommand):
    help = "Generate WebP variants (thumbnail, medium, full) for all photos"

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument(
            "--force",
            action="store_true",
            help="Regenerate variants even if they already exist",
        )
        parser.add_argument(
            "--gallery-only",
            action="store_true",
            help="Only process gallery photos",
        )
        parser.add_argument(
            "--pages-only",
            action="store_true",
            help="Only process page photos",
        )

    def handle(self, *args, **options) -> None:
        force = options["force"]
        gallery_only = options["gallery_only"]
        pages_only = options["pages_only"]

        total_processed = 0
        total_skipped = 0
        total_errors = 0

        # Process gallery photos
        if not pages_only:
            self.stdout.write(
                self.style.MIGRATE_HEADING("Processing gallery photos...")
            )
            processed, skipped, errors = self._process_photos(
                Photo.objects.all(), force=force
            )
            total_processed += processed
            total_skipped += skipped
            total_errors += errors

        # Process page photos
        if not gallery_only:
            self.stdout.write(self.style.MIGRATE_HEADING("Processing page photos..."))
            processed, skipped, errors = self._process_photos(
                PagePhoto.objects.all(), force=force
            )
            total_processed += processed
            total_skipped += skipped
            total_errors += errors

        # Summary
        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS(f"Processed: {total_processed} photo(s)"))
        if total_skipped:
            self.stdout.write(f"Skipped (already have variants): {total_skipped}")
        if total_errors:
            self.stdout.write(self.style.ERROR(f"Errors: {total_errors}"))

    def _process_photos(self, queryset, force: bool = False) -> tuple[int, int, int]:
        """Process a queryset of photos, returning (processed, skipped, errors) counts."""
        processed = 0
        skipped = 0
        errors = 0

        for photo in queryset.iterator():
            # Skip if variants already exist (unless force is set)
            if (
                not force
                and photo.image_webp
                and photo.image_thumbnail
                and photo.image_medium
            ):
                skipped += 1
                continue

            try:
                # Force regeneration of WebP variants and clean old files
                photo.regenerate_variants()
                processed += 1
                self.stdout.write(f"  Generated variants for: {photo}")
            except (OSError, ValueError) as e:
                errors += 1
                self.stderr.write(self.style.ERROR(f"  Error processing {photo}: {e}"))

        return processed, skipped, errors
