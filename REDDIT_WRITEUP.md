# Draft Reddit writeup for r/django

## Suggested title

Using one Django template for both the browser UI and a tagged PDF export

## Draft post

I put together a small Django sample around a pattern that feels cleaner than maintaining a separate PDF-only rendering layer.

The idea is:

- define the document structure once in semantic Django templates
- use that same partial for the normal browser page
- wrap it in a PDF-specific document template and hand it to Fullbleed for the export

I used an account summary for the demo because it maps to a common SaaS workflow: users review a page in the browser, then download the same information as a document.

The part I care about most is the accessibility angle.

Django teams already know how to build good HTML: headings, tables, landmarks, reading order, address blocks, link text, etc. The pain usually starts when that same content needs to become a PDF and suddenly there’s a second rendering stack with slightly different structure.

In this demo, the shared partial owns the semantics. The browser page includes it directly. The PDF route wraps it and sends the resulting HTML + CSS to Fullbleed for a tagged PDF export.

Core pattern:

```django
{# billing/account_summary_page.html #}
{% include "billing/_account_summary.html" %}
```

```python
document_html = render_to_string("billing/account_summary_pdf.html", context, request=request)
document_css = render_to_string("billing/account_summary_pdf.css", context, request=request)
pdf_bytes = renderer.render_tagged_pdf(
    renderer.build_request(summary=summary, html=document_html, css=document_css)
)
```

A nice side effect: the team has one place to review document semantics instead of trying to keep HTML and PDF templates in sync.

Also worth calling out: Fullbleed expects **HTML and CSS separately**. It ignores embedded `<style>` blocks in the HTML payload, which is easy to miss the first time around.

I’m curious how other Django teams are handling accessible PDFs today.

- Are you reusing semantic HTML structure?
- Are your exports living in a separate layer?
- Has anyone found a good way to keep browser and document accessibility aligned without a bunch of duplication?

## Optional closer if needed

If people want, I can share the small repo structure. It’s intentionally minimal: one app, one fixture, one shared semantic partial, one browser route, one real tagged-PDF route.

## Notes before posting

- Keep the tone technical and curious, not pitchy.
- Lead with the pattern, not the product.
- Mention that the demo uses a real tagged PDF export, not a mocked endpoint.
- If linking code, highlight the shared partial and the Fullbleed service boundary.
