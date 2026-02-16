from django.core.paginator import Paginator
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, render

from .models import Post, Tag

POSTS_PER_PAGE = 10


def post_list(request: HttpRequest) -> HttpResponse:
    posts = Post.objects.filter(published=True).prefetch_related("tags")
    paginator = Paginator(posts, POSTS_PER_PAGE)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)
    return render(
        request, "blog/post_list.html", {"page_obj": page_obj, "posts": page_obj}
    )


def post_detail(request: HttpRequest, slug: str) -> HttpResponse:
    post = get_object_or_404(Post, slug=slug, published=True)
    return render(request, "blog/post_detail.html", {"post": post})


def posts_by_tag(request: HttpRequest, slug: str) -> HttpResponse:
    tag = get_object_or_404(Tag, slug=slug)
    posts = tag.posts.filter(published=True).prefetch_related("tags")
    paginator = Paginator(posts, POSTS_PER_PAGE)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)
    return render(
        request,
        "blog/post_list.html",
        {"page_obj": page_obj, "posts": page_obj, "tag": tag},
    )
