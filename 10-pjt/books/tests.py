import json
import os
from types import SimpleNamespace
from unittest.mock import patch

from django.core.cache import cache
from django.test import Client, TestCase
from django.urls import reverse
from openai import OpenAIError

from .models import Book, Category


class RecommendationsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        category = Category.objects.create(name="과학")
        other_category = Category.objects.create(name="경제")
        common_fields = {
            "pub_date": "2026-01-01",
            "customer_review_rank": 0,
        }
        cls.book = Book.objects.create(
            title="우주 여행", description="우주 탐험과 행성 관측",
            category=category, **common_fields,
        )
        cls.related = Book.objects.create(
            title="행성 여행", description="우주 탐험과 행성 관측",
            category=category, **common_fields,
        )
        cls.other = Book.objects.create(
            title="경제 공부", description="금융 시장과 물가",
            category=other_category, **common_fields,
        )

    def setUp(self):
        self.url = reverse("books:recommendations", args=[self.book.pk])
        self.detail_url = reverse("books:detail", args=[self.book.pk])
        cache.clear()
        self.addCleanup(cache.clear)

    def test_detail_and_recommendations_with_csrf_and_without_gms(self):
        client = Client(enforce_csrf_checks=True)
        with patch.dict(os.environ, {"GMS_KEY": "", "GMS_URL": ""}):
            self.assertContains(client.get(self.detail_url), self.url)
            self.assertEqual(client.post(self.url).status_code, 403)
            response = client.post(self.url, HTTP_X_CSRFTOKEN=client.cookies["csrftoken"].value)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["source"], "catalog")
        self.assertEqual(
            [item["title"] for item in response.json()["books"]],
            [self.related.title, self.other.title],
        )
        self.assertEqual(
            response.json()["books"][0]["detail_url"],
            reverse("books:detail", args=[self.related.pk]),
        )

    @patch.dict(os.environ, {"GMS_KEY": "test-key", "GMS_URL": "https://example.com/v1"})
    @patch("books.recommendations.OpenAI")
    def test_ai_order_is_used_and_cached(self, openai):
        create = openai.return_value.__enter__.return_value.chat.completions.create
        create.return_value = SimpleNamespace(choices=[
            SimpleNamespace(message=SimpleNamespace(
                content=json.dumps([self.other.pk, self.related.pk])
            ))
        ])

        self.client.get(self.detail_url)
        create.assert_not_called()
        response = self.client.post(self.url).json()
        self.assertEqual(response["source"], "ai")
        self.assertEqual(
            [item["title"] for item in response["books"]], [self.other.title, self.related.title],
        )
        self.assertEqual(self.client.post(self.url).json(), response)
        create.assert_called_once()

    @patch.dict(os.environ, {"GMS_KEY": "test-key", "GMS_URL": "https://example.com/v1"})
    @patch("books.recommendations.OpenAI")
    def test_invalid_ids_and_api_errors_use_catalog(self, openai):
        create = openai.return_value.__enter__.return_value.chat.completions.create
        invalid_orders = ([self.related.pk, self.book.pk], [self.related.pk, self.related.pk])
        for order in invalid_orders:
            with self.subTest(order=order):
                create.return_value = SimpleNamespace(choices=[
                    SimpleNamespace(message=SimpleNamespace(content=json.dumps(order)))
                ])
                self.assertEqual(self.client.post(self.url).json()["source"], "catalog")

        create.side_effect = OpenAIError("service unavailable")
        self.assertEqual(self.client.post(self.url).json()["source"], "catalog")

    def test_empty_catalog_and_invalid_requests(self):
        Book.objects.exclude(pk=self.book.pk).delete()
        self.assertEqual(self.client.post(self.url).json(), {"source": "catalog", "books": []})
        self.assertEqual(self.client.get(self.url).status_code, 405)
        self.assertEqual(
            self.client.post(reverse("books:recommendations", args=[self.other.pk])).status_code,
            404,
        )
