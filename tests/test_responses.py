import pickle
from io import BytesIO
from typing import ClassVar
from unittest.mock import Mock

from django.core.mail import EmailMessage
from django.http import HttpRequest
from django.template import TemplateDoesNotExist
from django.template.loader import get_template
from django.template.response import ContentNotRenderedError
from django.test import RequestFactory, SimpleTestCase, override_settings
from django.urls import path
from django.views.generic import ListView
from pypdf import PdfReader

from django_fullbleed import PDFResponseMixin, PDFTemplateResponse, PDFTemplateView, render_pdf


def backend(name, templates):
    return {
        "NAME": name,
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "OPTIONS": {
            "loaders": [("django.template.loaders.locmem.Loader", templates)],
            "context_processors": ["django.template.context_processors.request"],
        },
    }


TEMPLATES = [
    backend(
        "first",
        {
            "ticket.html": "<h1>Order {{ number }}</h1>{% include 'item.html' %}",
            "item.html": "<p>{{ label }} {{ request.path }}</p>",
            "ticket.css": "@page { size: {{ width }}pt 208pt; margin: 12pt; }",
            "rows.html": "{% for row in object_list %}<p>Part {{ row }}</p>{% endfor %}",
        },
    ),
    backend(
        "second",
        {
            "ticket.html": "<h2>Other ticket {{ number }}</h2>",
            "ticket.css": "@page { size: 222pt 333pt; margin: 10pt; }",
        },
    ),
]


class Parts(PDFResponseMixin, ListView):
    template_name = "rows.html"
    queryset = ("FB-001", "FB-002")
    engine_options: ClassVar = {"document_lang": "en"}

    def get_filename(self):
        return f"parts-{len(self.object_list)}.pdf"

    def get_engine_options(self):
        return {**super().get_engine_options(), "document_title": "Parts list"}


urlpatterns = [
    path("parts/", Parts.as_view()),
    path(
        "order/<int:number>/",
        PDFTemplateView.as_view(
            template_name="ticket.html",
            css_template_name="ticket.css",
            extra_context={"width": 320},
        ),
    ),
]


@override_settings(TEMPLATES=TEMPLATES, ROOT_URLCONF=__name__)
class ResponseTests(SimpleTestCase):
    def setUp(self):
        self.request = RequestFactory().get("/orders/41/")

    def response(self, **kwargs):
        return PDFTemplateResponse(
            self.request,
            "ticket.html",
            {"number": "41", "label": "A&B <tag>", "width": 320},
            **kwargs,
        )

    def test_deferred_render_uses_final_context_and_callbacks_once(self):
        factory = Mock()
        factory.return_value.render_pdf.return_value = b"%PDF-test"
        response = self.response(
            engine_factory=factory,
            engine_options={"document_lang": "en"},
            css_template_name="ticket.css",
        )
        factory.assert_not_called()
        with self.assertRaises(ContentNotRenderedError):
            _ = response.content
        response.context_data.update(number="83", width=321)
        seen = []
        response.add_post_render_callback(lambda result: seen.append(result.content))
        self.assertIs(response.render(), response)
        response.render()
        factory.assert_called_once_with(document_lang="en")
        factory.return_value.render_pdf.assert_called_once_with(
            "<h1>Order 83</h1><p>A&amp;B &lt;tag&gt; /orders/41/</p>",
            "@page { size: 321pt 208pt; margin: 12pt; }",
        )
        self.assertEqual(seen, [b"%PDF-test"])

    def test_response_is_cacheable_without_retaining_render_inputs(self):
        response = self.response(engine_factory=lambda: Mock(render_pdf=lambda *_: b"ok"))
        with self.assertRaises(ContentNotRenderedError):
            pickle.dumps(response)
        cached = pickle.loads(pickle.dumps(response.render()))
        self.assertEqual(cached.content, b"ok")
        for attr in ("_request", "context_data", "engine_factory", "engine_options", "css"):
            self.assertFalse(hasattr(cached, attr))

    def test_http_headers_and_status(self):
        response = self.response(filename="order 41.pdf", headers={"X-Order": "41"}, status=201)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response["Content-Type"], "application/pdf")
        self.assertEqual(response["Content-Disposition"], 'attachment; filename="order 41.pdf"')
        self.assertEqual(response["X-Order"], "41")
        self.assertEqual(self.response()["Content-Disposition"], "inline")
        self.assertEqual(self.response(as_attachment=True)["Content-Disposition"], "attachment")
        inline = self.response(filename="reçu.pdf", as_attachment=False)
        self.assertEqual(inline["Content-Disposition"], "inline; filename*=utf-8''re%C3%A7u.pdf")
        manual = self.response(headers={"Content-Disposition": "attachment"})
        self.assertEqual(manual["Content-Disposition"], "attachment")

    def test_bad_filename_rejected_before_render(self):
        for name in ("", "  ", "../invoice.pdf", "C:\\tmp\\a.pdf", "x\r\nX-Other: 1", "x\x00", 12):
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.response(filename=name)

    def test_conflicting_options_rejected(self):
        for options in (
            {"css": "p{}", "css_template_name": "ticket.css"},
            {"content_type": "text/plain"},
            {"filename": "a.pdf", "headers": {"content-disposition": "inline"}},
        ):
            with self.subTest(options=options), self.assertRaises(ValueError):
                self.response(**options)

    def test_template_errors_are_visible(self):
        with self.assertRaises(TemplateDoesNotExist):
            self.response(css_template_name="absent.css").render()
        with self.assertRaises(TemplateDoesNotExist):
            render_pdf("absent.html")

    def test_renderer_exception_is_not_a_successful_download(self):
        factory = Mock(side_effect=RuntimeError("could not initialize renderer"))
        response = self.response(engine_factory=factory)
        with self.assertRaisesRegex(RuntimeError, "could not initialize"):
            response.render()
        self.assertFalse(response.is_rendered)

    def test_template_list_and_backend_apply_to_both_templates(self):
        data = render_pdf(
            ["absent.html", "ticket.html"],
            {"number": 45},
            css_template_name=["absent.css", "ticket.css"],
            using="second",
        )
        page = PdfReader(BytesIO(data)).pages[0]
        self.assertIn("Other ticket 45", page.extract_text())
        self.assertAlmostEqual(float(page.mediabox.width), 222, delta=0.1)

    def test_bytes_from_compiled_template_work_as_email_attachment(self):
        data = render_pdf(
            get_template("ticket.html"),
            {"number": 14},
            css="@page { size: 400pt 300pt; margin: 8pt; }",
        )
        message = EmailMessage(subject="Order 14")
        message.attach("order.pdf", data, "application/pdf")
        (attachment,) = [
            part for part in message.message().walk() if part.get_filename() == "order.pdf"
        ]
        self.assertEqual(attachment.get_content_type(), "application/pdf")
        self.assertEqual(attachment.get_payload(decode=True), data)
        page = PdfReader(BytesIO(data)).pages[0]
        self.assertAlmostEqual(float(page.mediabox.width), 400, delta=0.1)
        self.assertIn("Order 14", page.extract_text())

    def test_template_view_processes_url_kwargs_and_request(self):
        response = self.client.get("/order/312/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Disposition"], "inline")
        page = PdfReader(BytesIO(response.content)).pages[0]
        self.assertIn("Order 312", page.extract_text())
        self.assertIn("/order/312/", page.extract_text())
        self.assertAlmostEqual(float(page.mediabox.width), 320, delta=0.1)

    def test_generic_view_uses_object_list_and_dynamic_filename(self):
        response = self.client.get("/parts/")
        self.assertEqual(response["Content-Disposition"], 'attachment; filename="parts-2.pdf"')
        doc = PdfReader(BytesIO(response.content))
        self.assertEqual(doc.metadata.title, "Parts list")
        self.assertIn("Part FB-002", doc.pages[0].extract_text())
        self.assertEqual(Parts.engine_options, {"document_lang": "en"})

    def test_renderer_sees_literal_css_with_request(self):
        renderer = Mock()
        renderer.render_pdf.return_value = b"result"
        result = render_pdf(
            "ticket.html",
            request=HttpRequest(),
            css="h1 { color: teal; }",
            engine_factory=lambda: renderer,
        )
        self.assertEqual(result, b"result")
        self.assertEqual(renderer.render_pdf.call_args[0][1], "h1 { color: teal; }")
