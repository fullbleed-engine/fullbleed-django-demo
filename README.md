# django-fullbleed

Render a Django template as a PDF download, open it inline or attach the PDF bytes
to an email. Django resolves the templates and context. Fullbleed lays out the
pages locally using its Rust engine. You need Python 3.10+ and a compatible
Django 5.2 or 6.x installation.

[Compare the web page and PDF](https://fullbleed-engine.github.io/fullbleed-django-demo/) · [Open the statement](https://fullbleed-engine.github.io/fullbleed-django-demo/statement.pdf) · [Download the example project](https://github.com/fullbleed-engine/fullbleed-django-demo/archive/refs/heads/main.zip)

## Install

In your project's virtual environment, install the adapter from [PyPI](https://pypi.org/project/django-fullbleed/).

```sh
python -m pip install django-fullbleed
```

Pip installs Django and Fullbleed if needed. There's no browser service to run
or entry to add to `INSTALLED_APPS`. The adapter is pure Python. The Fullbleed
engine requires a [supported platform](https://docs.fullbleed.dev/getting-started/installation/).

## Your first view

[Download the two templates](https://fullbleed-engine.github.io/fullbleed-django-demo/statement-templates.zip)
and extract the `templates/` folder into a Django app in `INSTALLED_APPS`.
If you already have a templates folder, check for name conflicts before copying
[statement.html](https://github.com/fullbleed-engine/fullbleed-django-demo/blob/main/billing/templates/statement.html)
and [print.css](https://github.com/fullbleed-engine/fullbleed-django-demo/blob/main/billing/templates/print.css).

Add this view to `views.py`. It passes the same context to both templates.

```python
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
```

Import `statement` in your URL configuration and add `path("statement.pdf", statement)` to `urlpatterns`. Open
`/statement.pdf` and find **$2,424.00** on the page. Replace the example total
with data from a record the signed-in user can access.

Django renders the response after template-response middleware runs. A
filename triggers a download. Use `as_attachment=False` with the filename
to open the PDF inline. For short styles, pass `css="@page { size: A4; }"`
in place of `css_template_name`.

## Class-based views

Use `PDFTemplateView` wherever a Django `TemplateView` would suffice.

```python
from django_fullbleed import PDFTemplateView


class Statement(PDFTemplateView):
    template_name = "statement.html"
    extra_context = {"total": "$2,424.00"}
    css_template_name = "print.css"
    filename = "statement.pdf"
```

For a detail or list view, put `PDFResponseMixin` before your generic view.
Keep your existing access checks and query filtering in place. For example,
if your app has an `Invoice` model with an `owner` field, the following
view limits downloads to the signed-in user's invoices.

```python
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import DetailView
from django_fullbleed import PDFResponseMixin
from .models import Invoice


class InvoicePDF(LoginRequiredMixin, PDFResponseMixin, DetailView):
    template_name = "billing/invoice.html"
    css_template_name = "billing/print.css"

    def get_queryset(self):
        return Invoice.objects.filter(owner=self.request.user)

    def get_filename(self):
        return f"invoice-{self.object.pk}.pdf"

    def get_engine_options(self):
        return {"document_title": f"Invoice {self.object.pk}", "document_lang": "en"}
```

## Email attachments and background jobs

`render_pdf` returns bytes without requiring an HTTP request. In a worker,
load the authorized record and pass its data as you would for a normal
template. This example prepares the message without sending it.

```python
from django.core.mail import EmailMessage
from django_fullbleed import render_pdf

pdf = render_pdf(
    "statement.html",
    {"total": "$2,424.00"},
    css_template_name="print.css",
)
message = EmailMessage(subject="Account statement", body="Your statement is attached.")
message.attach("statement.pdf", pdf, "application/pdf")
```

## Templates and rendering

- Use normal Django includes, template inheritance, filters and autoescaping.
  `using` selects the template backend for both HTML and CSS.
- Supply a request to `render_pdf(..., request=request)` if templates need
  request context processors.
- `engine_options` takes [PdfEngine settings](https://docs.fullbleed.dev/).
  `engine_factory` can create a renderer with project-specific assets. The
  factory receives those options as keyword arguments and returns an object
  implementing `render_pdf(html, css)`. In a generic view, override
  `get_pdf_options()` to pass a factory or change response options.
- Use trusted templates, CSS and assets. Pass user data as escaped template
  values. A template is server-side code. Avoid accepting arbitrary HTML or
  paths from a request. Client-side scripts do not run during PDF rendering.
- The response is buffered in memory. Rendering errors propagate through
  Django. For large batches, use a background job and save the bytes outside
  the request path.

## Run the billing demo

From the top of the [downloaded project](https://github.com/fullbleed-engine/fullbleed-django-demo/archive/refs/heads/main.zip)
in a fresh virtual environment, run

```sh
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py loaddata demo
python manage.py runserver 127.0.0.1:8765
```

Open [the account](http://127.0.0.1:8765/accounts/northwind-analytics/).
Switch between **Web page** and **PDF preview**, then **Download PDF**.
The short example is at [statement.pdf](http://127.0.0.1:8765/statement.pdf).
The fixture uses fictional data. The local demo has debug settings and public
sample routes. Use your own authorization and production settings in a real app.

The billing view renders [one shared account partial](https://github.com/fullbleed-engine/fullbleed-django-demo/blob/main/billing/templates/billing/_account_summary.html).
The PDF uses a [print stylesheet](https://github.com/fullbleed-engine/fullbleed-django-demo/blob/main/billing/templates/billing/account_summary_pdf.css)
and requests tagged output. The demo writes the PDF to a temporary directory
for its preview and seed check. The seed result is a diagnostic. PDF/UA
conformance requires separate validation.

## Test the installed package

```sh
python -m pip install pypdf==6.19.0
python -m django test tests --settings=tests.settings
python manage.py test
```

The first command after installation runs adapter tests with isolated settings.
The second includes the billing demo. Tests read the output with pypdf and check
the text, page count, metadata and structure tree.

MIT license · [Fullbleed PDF Engine](https://github.com/fullbleed-engine/fullbleed-official)
