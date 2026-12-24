"""Print settings and an optional post-render diagnostic specific to this demo."""

from pathlib import Path
from tempfile import TemporaryDirectory


def statement_options(title):
    return {
        "document_title": title,
        "document_lang": "en",
        "pdf_profile": "tagged",
        "margin": "36pt",
        "footer_each": "Account statement   /   {page} of {pages}",
        "footer_font_size": 8,
        "footer_color": "#526568",
        "footer_y_from_bottom": "18pt",
    }


def add_seed_result(response, verify):
    # The optional seed checker takes a path. PDFTemplateResponse itself stays in memory.
    with TemporaryDirectory() as folder:
        path = Path(folder) / "statement.pdf"
        path.write_bytes(response.content)
        check = verify(str(path))
    response["X-Fullbleed-Seed-Verify"] = "pass" if check.get("ok") else "fail"


def preview_png(pdf):
    from fullbleed import PdfEngine

    with TemporaryDirectory() as folder:
        path = Path(folder) / "statement.pdf"
        path.write_bytes(pdf)
        return PdfEngine().render_finalized_pdf_image_pages(str(path), dpi=120)[0]
