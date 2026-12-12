import re
from typing import TYPE_CHECKING, Any

import markdown
from django import template
from django.utils.html import escape
from django.utils.safestring import SafeString, mark_safe

if TYPE_CHECKING:
    from pages.models import Page

register = template.Library()


@register.filter
def markdownify(text: str | None) -> SafeString | str:
    """Convert markdown text to HTML."""
    if not text:
        return ""
    html = markdown.markdown(
        text,
        extensions=["extra", "codehilite", "nl2br", "sane_lists"],
    )
    return mark_safe(html)


@register.filter
def markdownify_with_photos(text: str | None, page: "Page") -> SafeString | str:
    """Convert markdown text to HTML and replace [photo:N] or [photo:N:XX%] with actual images."""
    if not text:
        return ""

    # Get all photos for this page
    photos = list(page.photos.all().order_by("order"))

    def replace_photo(match: re.Match[str]) -> str:
        try:
            index = int(match.group(1)) - 1  # Convert to 0-based index
            scale = match.group(2)  # Optional scale percentage
            if 0 <= index < len(photos):
                photo = photos[index]
                style = f' style="max-width:{int(scale)}%"' if scale else ""
                alt_text = escape(photo.title or "")
                img_url = escape(photo.image.url)
                img_tag = (
                    f'<img src="{img_url}" alt="{alt_text}" '
                    f'class="content-photo" loading="lazy" decoding="async"{style}>'
                )
                if photo.srcset:
                    srcset = escape(photo.srcset)
                    sizes = escape(photo.sizes_attr)
                    return (
                        f"<picture>"
                        f'<source type="image/webp" srcset="{srcset}" sizes="{sizes}">'
                        f"{img_tag}"
                        f"</picture>"
                    )
                return img_tag
        except (ValueError, IndexError):
            pass
        return match.group(0)  # Return original if not found

    # Replace [photo:N] or [photo:N:XX%] patterns
    text = re.sub(r"\[photo:(\d+)(?::(\d+)%)?\]", replace_photo, text)

    # Convert markdown to HTML
    html = markdown.markdown(
        text,
        extensions=["extra", "codehilite", "nl2br", "sane_lists"],
    )
    return mark_safe(html)


@register.filter
def truncatewords_no_ellipsis(value: str | None, arg: Any) -> str:
    """Truncate text after a certain number of words without adding ellipsis."""
    if not value:
        return ""
    words = value.split()
    try:
        length = int(arg)
    except ValueError:
        return value
    if len(words) > length:
        return " ".join(words[:length])
    return value
