from __future__ import annotations

from django.core.paginator import Page, Paginator
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, render
from django.urls import reverse

from core.models import SiteSettings

from .models import Post, Tag

POSTS_PER_PAGE = 10


def _require_blog_enabled() -> None:
    if not SiteSettings.load().blog_enabled:
        raise Http404("Blog is disabled.")


def _pagination_urls(
    page_obj: Page[Post],
    base_url_name: str,
    page_url_name: str,
    extra_kwargs: dict[str, str] | None = None,
) -> tuple[str | None, str | None]:
    kwargs = extra_kwargs or {}
    prev_url: str | None = None
    next_url: str | None = None
    if page_obj.has_previous():
        prev_num = page_obj.previous_page_number()
        if prev_num == 1:
            prev_url = reverse(base_url_name, kwargs=kwargs)
        else:
            prev_url = reverse(page_url_name, kwargs={**kwargs, "page": prev_num})
    if page_obj.has_next():
        next_num = page_obj.next_page_number()
        next_url = reverse(page_url_name, kwargs={**kwargs, "page": next_num})
    return prev_url, next_url


def post_list(request: HttpRequest, page: int | None = None) -> HttpResponse:
    _require_blog_enabled()
    posts = Post.published_objects.prefetch_related("tags")
    paginator = Paginator(posts, POSTS_PER_PAGE)
    page_number = page if page is not None else request.GET.get("page")
    page_obj = paginator.get_page(page_number)
    prev_url, next_url = _pagination_urls(
        page_obj, "blog:post_list", "blog:post_list_page"
    )
    return render(
        request,
        "blog/post_list.html",
        {"page_obj": page_obj, "prev_url": prev_url, "next_url": next_url},
    )


def post_detail(request: HttpRequest, slug: str) -> HttpResponse:
    _require_blog_enabled()
    post = get_object_or_404(
        Post.published_objects.prefetch_related("tags", "images"),
        slug=slug,
    )
    return render(request, "blog/post_detail.html", {"post": post})


def posts_by_tag(
    request: HttpRequest, slug: str, page: int | None = None
) -> HttpResponse:
    _require_blog_enabled()
    tag = get_object_or_404(Tag, slug=slug)
    posts = Post.published_objects.filter(tags=tag).prefetch_related("tags")
    paginator = Paginator(posts, POSTS_PER_PAGE)
    page_number = page if page is not None else request.GET.get("page")
    page_obj = paginator.get_page(page_number)
    prev_url, next_url = _pagination_urls(
        page_obj,
        "blog:posts_by_tag",
        "blog:posts_by_tag_page",
        extra_kwargs={"slug": tag.slug},
    )
    return render(
        request,
        "blog/post_list.html",
        {
            "page_obj": page_obj,
            "tag": tag,
            "prev_url": prev_url,
            "next_url": next_url,
        },
    )
