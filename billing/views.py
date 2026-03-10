from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render
from django.template.loader import render_to_string

from .models import AccountSummary
from .services.fullbleed import FullbleedNotConfigured, FullbleedRenderer


def index(request):
    summaries = AccountSummary.objects.prefetch_related("line_items")
    return render(request, "billing/index.html", {"summaries": summaries})


def account_summary_detail(request, slug: str):
    summary = _get_summary(slug)
    context = _build_context(summary)
    return render(request, "billing/account_summary_page.html", context)


def account_summary_pdf_export(request, slug: str):
    summary = _get_summary(slug)
    context = _build_context(summary)
    document_html = render_to_string(
        "billing/account_summary_pdf.html", context, request=request
    )
    document_css = render_to_string(
        "billing/account_summary_pdf.css", context, request=request
    )
    renderer = FullbleedRenderer()
    fullbleed_request = renderer.build_request(
        summary=summary,
        html=document_html,
        css=document_css,
    )

    try:
        pdf_bytes = renderer.render_tagged_pdf(fullbleed_request)
        seed_verify = renderer.verify_pdf_seed(pdf_bytes)
    except FullbleedNotConfigured as exc:
        preview_context = {
            **context,
            "fullbleed_request": fullbleed_request,
            "fullbleed_message": str(exc),
        }
        return render(
            request,
            "billing/pdf_export_unavailable.html",
            preview_context,
            status=501,
        )

    response = HttpResponse(pdf_bytes, content_type="application/pdf")
    response["Content-Disposition"] = (
        f'attachment; filename="{fullbleed_request.file_name}"'
    )
    response["X-Fullbleed-Pdf-Profile"] = "tagged"
    response["X-Fullbleed-Seed-Verify"] = "pass" if seed_verify.get("ok") else "fail"
    return response


def _get_summary(slug: str) -> AccountSummary:
    queryset = AccountSummary.objects.prefetch_related("line_items")
    return get_object_or_404(queryset, slug=slug)


def _build_context(summary: AccountSummary) -> dict[str, object]:
    return {
        "summary": summary,
        "line_items": summary.line_items.all(),
        "page_title": f"{summary.company_name} account summary",
    }
