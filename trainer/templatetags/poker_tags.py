# ai generated code
# used in play_puzzle.html to make the conversion from database stored bigblind
# values into $ values, this file adds a shortcut for displaying $

# custom template filters for the trainer app
from decimal import Decimal, InvalidOperation
from django import template

register = template.Library()


@register.filter
def chips(bb_amount, big_blind):
    """Converts an amount stored in big blinds into a dollar string.

    Every amount in the database (pot_size, amount_to_call, and the amounts
    inside hand_history) is stored in big blinds, which keeps the puzzle
    independent of any particular stake. The dollar value of one big blind is
    hardcoded in the template that calls this filter, so the conversion only
    happens at display time.

    ex: 2 (bb) with a $2 big blind -> '$4'
        0.5 (bb) with a $2 big blind -> '$1'
        2.25 (bb) with a $2 big blind -> '$4.50'
    """
    try:
        dollars = Decimal(str(bb_amount)) * Decimal(str(big_blind))
    except (InvalidOperation, TypeError, ValueError):
        return ''

    dollars = dollars.quantize(Decimal('0.01'))

    # show whole dollars without the trailing '.00', otherwise keep the cents
    if dollars == dollars.to_integral_value():
        return f"${dollars:.0f}"
    return f"${dollars:.2f}"
