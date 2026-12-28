"""Publish a static example from a new in-memory database containing only demo.json."""

import os
from argparse import ArgumentParser
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile, ZipInfo

import django
from django.conf import settings
from django.core.management import call_command
from django.test import Client
from django.urls import reverse


def template_archive():
    """Bundle only the two public files the small statement view loads."""
    root = Path(__file__).parent / "billing" / "templates"
    buffer = BytesIO()
    with ZipFile(buffer, "w") as archive:
        for name in ("statement.html", "print.css"):
            entry = ZipInfo(f"templates/{name}")
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, (root / name).read_text(encoding="utf-8"))
    return buffer.getvalue()


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    dest = parser.parse_args().out

    os.environ["DJANGO_SETTINGS_MODULE"] = "fullbleed_demo.settings"
    settings.DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}
    django.setup()
    call_command("migrate", interactive=False, verbosity=0)
    call_command("loaddata", "demo", verbosity=0)

    client = Client()
    args = ["northwind-analytics"]
    page = client.get(reverse("billing:account-summary", args=args))
    pdf_url = reverse("billing:account-summary-pdf", args=args)
    preview_url = reverse("billing:account-summary-preview", args=args)
    pdf = client.get(pdf_url)
    preview = client.get(preview_url)
    if not all(response.status_code == 200 for response in (page, pdf, preview)):
        raise RuntimeError("Failed to render the sample account")
    if not pdf.content.startswith(b"%PDF") or pdf.get("X-Fullbleed-Seed-Verify") != "pass":
        raise RuntimeError("Unexpected PDF or seed check result")
    if not preview.content.startswith(b"\x89PNG\r\n\x1a\n"):
        raise RuntimeError("Unexpected preview")
    html = page.content.decode("utf-8")
    for old, new in (
        ('href="/"', 'href="./"'),
        (f'href="{pdf_url}"', 'href="statement.pdf"'),
        (f'data-src="{preview_url}"', 'data-src="statement.png"'),
        (
            'href="https://github.com/fullbleed-engine/fullbleed-django-demo#your-first-view"',
            'href="statement-templates.zip" download',
        ),
    ):
        if old not in html:
            raise RuntimeError(f"Expected link missing from demo page: {old}")
        html = html.replace(old, new)
    if 'href="/' in html or 'src="/' in html:
        raise RuntimeError("Unexpected root-relative link in the hosted example")
    dest.mkdir(parents=True, exist_ok=False)
    (dest / "index.html").write_text(html, encoding="utf-8", newline="\n")
    (dest / "statement-templates.zip").write_bytes(template_archive())
    (dest / "statement.pdf").write_bytes(pdf.content)
    (dest / "statement.png").write_bytes(preview.content)


if __name__ == "__main__":
    main()
