import html
import re
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

from django.test import TestCase
from django.urls import reverse
from pypdf import PdfReader

from export_demo import template_archive


class BillingViewsTests(TestCase):
    fixtures = ("demo.json",)

    def test_copyable_view_matches_the_working_example(self):
        page = self.client.get(reverse("billing:account-summary", args=["northwind-analytics"]))
        snippet = page.content.decode().split('<code id="snippet">')[1].split("</code>")[0]
        displayed = html.unescape(re.sub(r"</?[bi]>", "", snippet))
        source = Path(__file__).with_name("quickstart.py").read_text(encoding="utf-8").strip()
        self.assertEqual(displayed, source)
        response = self.client.get(reverse("billing:statement"))
        self.assertEqual(response["Content-Disposition"], 'attachment; filename="statement.pdf"')
        doc = PdfReader(BytesIO(response.content))
        self.assertEqual(len(doc.pages), 1)
        self.assertIn("$2,424.00", doc.pages[0].extract_text())
        self.assertAlmostEqual(float(doc.pages[0].mediabox.width), 420, delta=1)

    def test_quickstart_install_and_source_files(self):
        page = self.client.get(reverse("billing:account-summary", args=["northwind-analytics"]))
        self.assertContains(
            page, 'id="install-command">python -m pip install django-fullbleed</code>'
        )
        self.assertContains(page, 'href="https://pypi.org/project/django-fullbleed/"')
        bundle = template_archive()
        self.assertEqual(bundle, template_archive())
        with ZipFile(BytesIO(bundle)) as archive:
            self.assertEqual(
                archive.namelist(), ["templates/statement.html", "templates/print.css"]
            )
            for name in archive.namelist():
                source = Path(__file__).parent / name
                self.assertEqual(archive.read(name), source.read_text(encoding="utf-8").encode())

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
        self.assertEqual(
            response["Content-Disposition"],
            'attachment; filename="northwind-analytics-account-summary.pdf"',
        )
        self.assertEqual(response["Cache-Control"], "private, no-store")
        pdf = PdfReader(BytesIO(response.content))
        self.assertEqual(len(pdf.pages), 1)
        self.assertEqual(pdf.metadata.title, "Northwind Analytics account summary")
        catalog = pdf.trailer["/Root"]
        self.assertEqual(catalog["/Lang"], "en")
        self.assertIn("/StructTreeRoot", catalog)
        self.assertTrue(catalog["/MarkInfo"]["/Marked"])
        text = " ".join(pdf.pages[0].extract_text().split())
        for item in (
            "ACC-2026-03-001",
            "Platform subscription",
            "Workflow automation add-on",
            "Support priority bundle",
            "Accessibility program credit",
            "leila@northwind.example",
            "Account statement",
            "1 of 1",
        ):
            self.assertIn(item, text)
        self.assertEqual(text.count("$2,424.00"), 2)

    def test_preview_is_a_png_from_the_account_pdf(self):
        url = reverse("billing:account-summary-preview", args=["northwind-analytics"])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "image/png")
        self.assertTrue(response.content.startswith(b"\x89PNG\r\n\x1a\n"))
        self.assertEqual(response["Cache-Control"], "private, no-store")

    def test_missing_account_is_not_exported(self):
        url = reverse("billing:account-summary-pdf", args=["missing"])
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_seed_failure_is_reported_without_replacing_the_pdf(self):
        url = reverse("billing:account-summary-pdf", args=["northwind-analytics"])
        with patch("fullbleed.verify_pdf_ua_seed", return_value={"ok": False}):
            response = self.client.get(url)
        self.assertEqual(response["X-Fullbleed-Seed-Verify"], "fail")
        self.assertTrue(response.content.startswith(b"%PDF"))

    def test_browser_and_pdf_follow_the_same_data(self):
        from .models import AccountSummary

        AccountSummary.objects.update(company_name="Aster & Coast")
        route = ["northwind-analytics"]
        web = self.client.get(reverse("billing:account-summary", args=route))
        pdf = self.client.get(reverse("billing:account-summary-pdf", args=route))
        self.assertContains(web, "Aster &amp; Coast")
        self.assertIn("Aster & Coast", PdfReader(BytesIO(pdf.content)).pages[0].extract_text())
