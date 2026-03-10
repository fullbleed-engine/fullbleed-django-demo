from django.contrib import admin

from .models import AccountSummary, ChargeLineItem


class ChargeLineItemInline(admin.TabularInline):
    model = ChargeLineItem
    extra = 0


@admin.register(AccountSummary)
class AccountSummaryAdmin(admin.ModelAdmin):
    list_display = ("company_name", "statement_id", "period_start", "period_end", "due_on")
    prepopulated_fields = {"slug": ("company_name",)}
    inlines = [ChargeLineItemInline]
