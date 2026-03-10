from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile

from billing.models import AccountSummary


@dataclass(frozen=True)
class FullbleedPdfRequest:
    document_title: str
    file_name: str
    html: str
    css: str
    narrative: str


class FullbleedNotConfigured(RuntimeError):
    pass


class FullbleedRenderer:
    def build_request(
        self,
        *,
        summary: AccountSummary,
        html: str,
        css: str,
    ) -> FullbleedPdfRequest:
        return FullbleedPdfRequest(
            document_title=f"{summary.company_name} account summary",
            file_name=f"{summary.slug}-account-summary.pdf",
            html=html,
            css=css,
            narrative=(
                "Fullbleed receives a PDF-specific HTML document plus a separate CSS "
                "payload that wraps the same semantic account-summary partial used by "
                "the browser view."
            ),
        )

    def render_tagged_pdf(self, request: FullbleedPdfRequest) -> bytes:
        try:
            from fullbleed import PdfEngine
        except ImportError as exc:
            raise FullbleedNotConfigured(
                "Fullbleed is not installed. Add `fullbleed>=0.6.9` to your environment "
                "to enable real tagged PDF export."
            ) from exc

        engine = PdfEngine(
            document_title=request.document_title,
            document_lang="en",
            pdf_profile="tagged",
            margin="0.5in",
            footer_each="Generated with Fullbleed — Page {page} of {pages}",
            footer_font_size=8,
            footer_color="#5d6873",
            footer_y_from_bottom="0.25in",
        )
        return engine.render_pdf(request.html, request.css)

    def verify_html(self, request: FullbleedPdfRequest) -> dict[str, object]:
        try:
            from fullbleed import PdfEngine
        except ImportError as exc:
            raise FullbleedNotConfigured(
                "Fullbleed is not installed. HTML accessibility verification is unavailable."
            ) from exc

        engine = PdfEngine(
            document_title=request.document_title,
            document_lang="en",
            pdf_profile="tagged",
            margin="0.5in",
        )
        return engine.verify_accessibility_html(request.html, request.css)

    def verify_pdf_seed(self, pdf_bytes: bytes) -> dict[str, object]:
        try:
            from fullbleed import verify_pdf_ua_seed
        except ImportError as exc:
            raise FullbleedNotConfigured(
                "Fullbleed is not installed. PDF seed verification is unavailable."
            ) from exc

        with NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
            tmp.write(pdf_bytes)
            tmp_path = Path(tmp.name)

        try:
            return verify_pdf_ua_seed(str(tmp_path))
        finally:
            tmp_path.unlink(missing_ok=True)
