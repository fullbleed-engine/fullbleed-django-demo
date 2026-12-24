from django.urls import path

from . import quickstart, views

app_name = "billing"

urlpatterns = [
    path("", views.index, name="index"),
    path("statement.pdf", quickstart.statement, name="statement"),
    path("accounts/<slug:slug>/", views.account_summary_detail, name="account-summary"),
    path(
        "accounts/<slug:slug>/preview.png",
        views.account_summary_preview,
        name="account-summary-preview",
    ),
    path(
        "accounts/<slug:slug>/export/pdf/",
        views.account_summary_pdf_export,
        name="account-summary-pdf",
    ),
]
