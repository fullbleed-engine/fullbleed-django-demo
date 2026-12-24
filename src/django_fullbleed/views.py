"""Class-based PDF views that compose with Django's generic views."""

from django.views.generic import TemplateView
from django.views.generic.base import TemplateResponseMixin

from .responses import PDFTemplateResponse


class PDFResponseMixin(TemplateResponseMixin):
    """Place before a Django generic view, for example PDFResponseMixin, DetailView."""

    response_class = PDFTemplateResponse
    filename = None
    as_attachment = None
    css = ""
    css_template_name = None
    engine_options = None

    def get_filename(self):
        return self.filename

    def get_engine_options(self):
        return dict(self.engine_options or {})

    def get_pdf_options(self):
        return {
            "filename": self.get_filename(),
            "as_attachment": self.as_attachment,
            "css": self.css,
            "css_template_name": self.css_template_name,
            "engine_options": self.get_engine_options(),
        }

    def render_to_response(self, context, **response_kwargs):
        options = {**self.get_pdf_options(), **response_kwargs}
        return super().render_to_response(context, **options)


class PDFTemplateView(PDFResponseMixin, TemplateView):
    """A TemplateView that returns a PDF."""
