from typing import Any

from django.core.management.base import BaseCommand
from django.db.models import Q
from PIL import Image, ImageOps

from gallery.models import Photo


class Command(BaseCommand):
    help = "Update image dimensions for all photos that have width/height of 0"

    def handle(self, *args: Any, **options: Any) -> None:
        photos = Photo.objects.filter(Q(image_width=0) | Q(image_height=0))
        count = 0
        for photo in photos:
            try:
                with Image.open(photo.image.path) as raw_img:
                    img = ImageOps.exif_transpose(raw_img)
                    photo.image_width = img.width
                    photo.image_height = img.height
                photo.save(update_fields=["image_width", "image_height"])
                count += 1
                self.stdout.write(
                    f"Updated {photo}: {photo.image_width}x{photo.image_height}"
                )
            except (OSError, ValueError) as e:
                self.stderr.write(f"Error processing {photo}: {e}")

        self.stdout.write(self.style.SUCCESS(f"Successfully updated {count} photo(s)"))
