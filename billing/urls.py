from django.urls import path

from . import views

app_name = "billing"

urlpatterns = [
    path("", views.index, name="index"),
    path("accounts/<slug:slug>/", views.account_summary_detail, name="account-summary"),
    path(
        "accounts/<slug:slug>/export/pdf/",
        views.account_summary_pdf_export,
        name="account-summary-pdf",
    ),
]
