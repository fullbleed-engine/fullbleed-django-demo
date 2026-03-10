from django.test import TestCase
from django.urls import reverse


class BillingViewsTests(TestCase):
    fixtures = ["demo.json"]

    def test_index_lists_demo_account(self):
        response = self.client.get(reverse("billing:index"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Northwind Analytics")

    def test_account_summary_page_renders_shared_content(self):
        response = self.client.get(
            reverse("billing:account-summary", args=["northwind-analytics"])
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Platform subscription")
        self.assertContains(response, "Accessibility program credit")

    def test_pdf_route_returns_a_real_pdf_when_fullbleed_is_available(self):
        response = self.client.get(
            reverse("billing:account-summary-pdf", args=["northwind-analytics"])
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/pdf")
        self.assertEqual(response["X-Fullbleed-Pdf-Profile"], "tagged")
        self.assertEqual(response["X-Fullbleed-Seed-Verify"], "pass")
        self.assertTrue(response.content.startswith(b"%PDF"))
