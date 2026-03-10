from decimal import Decimal

from django.db import models


class AccountSummary(models.Model):
    slug = models.SlugField(unique=True)
    company_name = models.CharField(max_length=200)
    primary_contact_name = models.CharField(max_length=120)
    primary_contact_email = models.EmailField()
    account_manager_name = models.CharField(max_length=120)
    account_manager_email = models.EmailField()
    plan_name = models.CharField(max_length=80)
    statement_id = models.CharField(max_length=40, unique=True)
    period_start = models.DateField()
    period_end = models.DateField()
    generated_on = models.DateField()
    due_on = models.DateField()
    seats_included = models.PositiveIntegerField(default=0)
    seats_used = models.PositiveIntegerField(default=0)
    open_support_tickets = models.PositiveIntegerField(default=0)
    notes = models.TextField(blank=True)
    accessibility_note = models.TextField(blank=True)

    class Meta:
        ordering = ["company_name"]

    def __str__(self) -> str:
        return f"{self.company_name} ({self.statement_id})"

    @property
    def total_due(self) -> Decimal:
        return sum((item.line_total for item in self.line_items.all()), Decimal("0.00"))

    @property
    def seat_delta(self) -> int:
        return self.seats_used - self.seats_included


class ChargeLineItem(models.Model):
    summary = models.ForeignKey(
        AccountSummary,
        on_delete=models.CASCADE,
        related_name="line_items",
    )
    sort_order = models.PositiveIntegerField(default=0)
    label = models.CharField(max_length=120)
    detail = models.CharField(max_length=255)
    quantity = models.DecimalField(max_digits=9, decimal_places=2, default=Decimal("1.00"))
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    line_total = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        ordering = ["sort_order", "id"]

    def __str__(self) -> str:
        return f"{self.label} for {self.summary.company_name}"
