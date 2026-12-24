from django_fullbleed import (
    PDFTemplateResponse,
)


def statement(request):
    return PDFTemplateResponse(
        request,
        "statement.html",
        {"total": "$2,424.00"},
        css_template_name="print.css",
        filename="statement.pdf",
    )
