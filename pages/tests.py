from django.test import TestCase

from .models import Page


class PageModelTest(TestCase):
    def test_str_returns_title(self) -> None:
        page, _ = Page.objects.get_or_create(
            slug="test-page", defaults={"title": "Test Page", "content": "Test content"}
        )
        self.assertEqual(str(page), page.title)


class PageViewsTest(TestCase):
    def setUp(self) -> None:
        # Pages may already exist from data migration, so use get_or_create
        Page.objects.get_or_create(
            slug="about", defaults={"title": "About", "content": "About content"}
        )
        Page.objects.get_or_create(
            slug="contact", defaults={"title": "Contact", "content": "Contact content"}
        )

    def test_about_view(self) -> None:
        response = self.client.get("/about/")
        self.assertEqual(response.status_code, 200)

    def test_contact_view(self) -> None:
        response = self.client.get("/contact/")
        self.assertEqual(response.status_code, 200)
