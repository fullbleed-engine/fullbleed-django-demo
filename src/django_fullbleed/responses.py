"""PDF rendering with Django's template selection and deferred response lifecycle."""

from django.template.response import TemplateResponse
from django.utils.http import content_disposition_header


def _disposition(filename, as_attachment):
    if filename is not None:
        if not isinstance(filename, str) or not filename.strip():
            raise ValueError("filename must be a non-empty string")
        if "/" in filename or "\\" in filename or not filename.isprintable():
            raise ValueError("filename must be a printable file name without a path")
    if as_attachment is None:
        as_attachment = filename is not None
    return content_disposition_header(as_attachment, filename) or "inline"


class PDFTemplateResponse(TemplateResponse):
    """Defer template resolution and PDF generation until Django renders the response.

    A filename requests a download unless as_attachment=False. CSS can be a literal
    string or another Django template. Pass PdfEngine constructor keywords in
    engine_options, or supply an engine_factory that accepts these keywords.
    """

    rendering_attrs = TemplateResponse.rendering_attrs + [
        "css",
        "css_template_name",
        "engine_options",
        "engine_factory",
    ]

    def __init__(
        self,
        request,
        template,
        context=None,
        *,
        filename=None,
        as_attachment=None,
        css="",
        css_template_name=None,
        engine_options=None,
        engine_factory=None,
        using=None,
        status=None,
        headers=None,
        content_type=None,
    ):
        if css and css_template_name is not None:
            raise ValueError("Supply either css or css_template_name")
        if content_type not in (None, "application/pdf"):
            raise ValueError("PDFTemplateResponse requires application/pdf")
        super().__init__(
            request,
            template,
            context,
            using=using,
            status=status,
            headers=headers,
            content_type="application/pdf",
        )
        if self.has_header("Content-Disposition"):
            if filename is not None or as_attachment is not None:
                raise ValueError("Content-Disposition conflicts with filename or as_attachment")
        else:
            self["Content-Disposition"] = _disposition(filename, as_attachment)
        self.css = css
        self.css_template_name = css_template_name
        self.engine_options = dict(engine_options or {})
        self.engine_factory = engine_factory

    @property
    def rendered_content(self):
        template = self.resolve_template(self.template_name)
        context = self.resolve_context(self.context_data)
        html = template.render(context, self._request)
        css = self.css
        if self.css_template_name is not None:
            stylesheet = self.resolve_template(self.css_template_name)
            css = stylesheet.render(context, self._request)

        factory = self.engine_factory
        if factory is None:
            from fullbleed import PdfEngine

            factory = PdfEngine
        return factory(**self.engine_options).render_pdf(html, css)


def render_pdf(
    template_name,
    context=None,
    *,
    request=None,
    css="",
    css_template_name=None,
    using=None,
    engine_options=None,
    engine_factory=None,
):
    """Return PDF bytes for attachments, management commands and background jobs."""
    response = PDFTemplateResponse(
        request,
        template_name,
        context,
        css=css,
        css_template_name=css_template_name,
        using=using,
        engine_options=engine_options,
        engine_factory=engine_factory,
    )
    return response.render().content
