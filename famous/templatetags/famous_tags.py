# custom template filters for the famous app
#
# famous hands store real chip amounts (10000, 185000, ...) rather than the
# big blinds the trainer's puzzles use, so poker_tags.chips is not the right
# filter here - these numbers only need thousands separators to be readable.
from decimal import Decimal, InvalidOperation

from django import template

register = template.Library()


@register.filter
def money(amount):
    """Formats a chip amount as a dollar string with thousands separators.

    ex: 185000  -> '$185,000'
        10000.5 -> '$10,000.50'
        None    -> ''
    """
    try:
        value = Decimal(str(amount))
    except (InvalidOperation, TypeError, ValueError):
        return ''

    value = value.quantize(Decimal('0.01'))

    # whole amounts lose the trailing '.00', anything else keeps its cents
    if value == value.to_integral_value():
        return f"${value:,.0f}"
    return f"${value:,.2f}"
