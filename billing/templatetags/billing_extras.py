from decimal import Decimal, InvalidOperation

from django import template

register = template.Library()


@register.filter
def currency(value) -> str:
    if value in (None, ""):
        return ""

    try:
        amount = Decimal(value)
    except (InvalidOperation, TypeError):
        return str(value)

    prefix = "-$" if amount < 0 else "$"
    return f"{prefix}{abs(amount):,.2f}"
