from django.db import models
from django.urls import reverse

from core.models import TimeStampedModel


class Page(TimeStampedModel):
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True, db_index=True)
    content = models.TextField()

    def __str__(self) -> str:
        return str(self.title)

    def get_absolute_url(self) -> str:
        return reverse("page_detail", kwargs={"slug": self.slug})
