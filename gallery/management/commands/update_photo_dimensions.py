from django.core.management.base import BaseCommand
from PIL import Image

from gallery.models import Photo


class Command(BaseCommand):
    help = "Update image dimensions for all photos that have width/height of 0"

    def handle(self, *args, **options):
        photos = Photo.objects.filter(image_width=0) | Photo.objects.filter(
            image_height=0
        )
        count = 0
        for photo in photos:
            try:
                img = Image.open(photo.image.path)
                photo.image_width = img.width
                photo.image_height = img.height
                photo.save(update_fields=["image_width", "image_height"])
                count += 1
                self.stdout.write(f"Updated {photo}: {img.width}x{img.height}")
            except Exception as e:
                self.stderr.write(f"Error processing {photo}: {e}")

        self.stdout.write(self.style.SUCCESS(f"Successfully updated {count} photo(s)"))
