from django.apps import AppConfig, apps
from django.db.models.signals import post_delete


class CoreConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "core"

    def ready(self) -> None:
        from .models import ImageResizeMixin, delete_image_files_on_delete

        for model in apps.get_models():
            if issubclass(model, ImageResizeMixin):
                post_delete.connect(
                    delete_image_files_on_delete,
                    sender=model,
                    dispatch_uid=f"delete_images_{model._meta.label_lower}",
                )
