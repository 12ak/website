from django.core.validators import FileExtensionValidator

# Validator for image uploads - only allow common image formats
validate_image_extension = FileExtensionValidator(
    allowed_extensions=["jpg", "jpeg", "png", "gif", "webp"],
    message="Only JPG, JPEG, PNG, GIF, and WebP image files are allowed.",
)
