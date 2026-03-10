from decimal import Decimal

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="AccountSummary",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("slug", models.SlugField(unique=True)),
                ("company_name", models.CharField(max_length=200)),
                ("primary_contact_name", models.CharField(max_length=120)),
                ("primary_contact_email", models.EmailField(max_length=254)),
                ("account_manager_name", models.CharField(max_length=120)),
                ("account_manager_email", models.EmailField(max_length=254)),
                ("plan_name", models.CharField(max_length=80)),
                ("statement_id", models.CharField(max_length=40, unique=True)),
                ("period_start", models.DateField()),
                ("period_end", models.DateField()),
                ("generated_on", models.DateField()),
                ("due_on", models.DateField()),
                ("seats_included", models.PositiveIntegerField(default=0)),
                ("seats_used", models.PositiveIntegerField(default=0)),
                ("open_support_tickets", models.PositiveIntegerField(default=0)),
                ("notes", models.TextField(blank=True)),
                ("accessibility_note", models.TextField(blank=True)),
            ],
            options={"ordering": ["company_name"]},
        ),
        migrations.CreateModel(
            name="ChargeLineItem",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("sort_order", models.PositiveIntegerField(default=0)),
                ("label", models.CharField(max_length=120)),
                ("detail", models.CharField(max_length=255)),
                ("quantity", models.DecimalField(decimal_places=2, default=Decimal("1.00"), max_digits=9)),
                ("unit_price", models.DecimalField(decimal_places=2, max_digits=10)),
                ("line_total", models.DecimalField(decimal_places=2, max_digits=10)),
                (
                    "summary",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="line_items",
                        to="billing.accountsummary",
                    ),
                ),
            ],
            options={"ordering": ["sort_order", "id"]},
        ),
    ]
