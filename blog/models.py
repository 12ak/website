from django.db import models
from django.urls import reverse

from core.models import SlugMixin, TimeStampedModel
from core.validators import validate_image_extension


class PublishedManager(models.Manager):
    """Manager that returns only published posts."""

    def get_queryset(self):
        return super().get_queryset().filter(published=True)


class Tag(SlugMixin, models.Model):
    name = models.CharField(max_length=100, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return str(self.name)

    def get_slug_source(self) -> str:
        return str(self.name)

    def get_absolute_url(self) -> str:
        return reverse("blog:posts_by_tag", kwargs={"slug": self.slug})


class Post(SlugMixin, TimeStampedModel):
    title = models.CharField(max_length=200)
    content = models.TextField()
    excerpt = models.TextField(blank=True, help_text="Short summary for listing pages.")
    featured_image = models.ImageField(
        upload_to="blog/images/", blank=True, validators=[validate_image_extension]
    )
    tags = models.ManyToManyField(Tag, blank=True, related_name="posts")
    published = models.BooleanField(default=False)

    objects = models.Manager()
    published_objects = PublishedManager()

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return str(self.title)

    def get_slug_source(self) -> str:
        return str(self.title)

    def get_absolute_url(self) -> str:
        return reverse("blog:post_detail", kwargs={"slug": self.slug})


class PostImage(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField(
        upload_to="blog/images/", validators=[validate_image_extension]
    )
    alt_text = models.CharField(max_length=200, blank=True)
    caption = models.CharField(max_length=300, blank=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order"]

    def __str__(self) -> str:
        return f"{self.post.title} - image {self.order}"
