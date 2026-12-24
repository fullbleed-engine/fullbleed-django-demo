from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render

from django_fullbleed import PDFTemplateResponse

from .models import AccountSummary
from .services.fullbleed import add_seed_result, preview_png, statement_options


def index(request):
    summaries = AccountSummary.objects.prefetch_related("line_items")
    return render(request, "billing/index.html", {"summaries": summaries})


def account_summary_detail(request, slug: str):
    return render(request, "billing/account_summary_page.html", _build_context(_get_summary(slug)))


def account_summary_pdf_export(request, slug: str):
    summary = _get_summary(slug)
    context = _build_context(summary)
    filename = f"{summary.slug}-account-summary.pdf"
    template = "billing/account_summary_pdf.html"
    try:
        from fullbleed import PdfEngine, verify_pdf_ua_seed
    except ImportError:
        return render(
            request,
            "billing/pdf_export_unavailable.html",
            {
                **context,
                "fullbleed_message": "Install this project's requirements to enable PDF export.",
            },
            status=501,
        )

    response = PDFTemplateResponse(
        request,
        template,
        context,
        filename=filename,
        css_template_name="billing/account_summary_pdf.css",
        engine_options=statement_options(context["page_title"]),
        engine_factory=PdfEngine,
        headers={"X-Fullbleed-Pdf-Profile": "tagged", "Cache-Control": "private, no-store"},
    )
    response.add_post_render_callback(lambda result: add_seed_result(result, verify_pdf_ua_seed))
    return response


def account_summary_preview(request, slug: str):
    response = account_summary_pdf_export(request, slug)
    if response.status_code != 200:
        return response
    return HttpResponse(
        preview_png(response.render().content),
        content_type="image/png",
        headers={"Cache-Control": "private, no-store"},
    )


def _get_summary(slug: str):
    queryset = AccountSummary.objects.prefetch_related("line_items")
    return get_object_or_404(queryset, slug=slug)


def _build_context(summary: AccountSummary) -> dict[str, object]:
    return {
        "summary": summary,
        "line_items": summary.line_items.all(),
        "page_title": f"{summary.company_name} account summary",
    }
