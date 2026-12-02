# ai generated
# functions for calculating equity from given cards and bets
# used in ./views.py
from collections import Counter
from decimal import Decimal

RANKS = '23456789TJQKA'
RANK_VALUE = {r: i + 2 for i, r in enumerate(RANKS)}  # '2' -> 2, ..., 'A' -> 14
SUITS = 'hdcs'
FULL_DECK = [f"{r}{s}" for r in RANKS for s in SUITS]


def _has_flush(cards):
    suit_counts = Counter(c[1] for c in cards)
    return any(count >= 5 for count in suit_counts.values())


def _has_straight(cards):
    values = {RANK_VALUE[c[0]] for c in cards}
    if 14 in values:
        values.add(1)  # Ace can play low (A-2-3-4-5)
    sorted_vals = sorted(values)
    streak = 1
    for i in range(1, len(sorted_vals)):
        if sorted_vals[i] == sorted_vals[i - 1] + 1:
            streak += 1
            if streak >= 5:
                return True
        else:
            streak = 1
    return False


def _hand_tier(cards):
    """
    Returns a numeric strength tier for a 5- or 6-card hand:
      0 = High card
      1 = One pair
      2 = Two pair
      3 = Three of a kind
      4 = Straight
      5 = Flush
      6 = Full house
      7 = Four of a kind
    """
    rank_counts = sorted(Counter(c[0] for c in cards).values(), reverse=True)
    is_flush = _has_flush(cards)
    is_straight = _has_straight(cards)

    if rank_counts[0] == 4:
        return 7
    if rank_counts[0] == 3 and len(rank_counts) > 1 and rank_counts[1] >= 2:
        return 6
    if is_flush:
        return 5
    if is_straight:
        return 4
    if rank_counts[0] == 3:
        return 3
    if rank_counts[0] == 2 and len(rank_counts) > 1 and rank_counts[1] == 2:
        return 2
    if rank_counts[0] == 2:
        return 1
    return 0


def count_outs(hole_cards, board_cards):
    """
    Counts how many unseen cards improve Hero's hand tier on the next street.
    Ignores cards that only pair the board without improving Hero's own cards.
    """
    if len(board_cards) not in (3, 4):
        return 0

    known = set(hole_cards) | set(board_cards)
    hero_ranks = {c[0] for c in hole_cards}
    current_tier = _hand_tier(hole_cards + board_cards)
    out_cards = set()

    for card in FULL_DECK:
        if card in known:
            continue
        new_tier = _hand_tier(hole_cards + board_cards + [card])
        if new_tier > current_tier:
            if new_tier >= 4 or card[0] in hero_ranks:
                out_cards.add(card)

    return len(out_cards)


def calculate_equity_and_action(hole_cards, board_cards, pot_size, amount_to_call):
    """
    Calculates Hero's approximate equity (%) using the Rule of 4 (flop) / Rule of 2 (turn)
    and compares it against breakeven equity to return ('C' or 'F').
    """
    outs = count_outs(hole_cards, board_cards)

    if len(board_cards) == 3:
        # Flop: 2 cards to come -> Rule of 4 (capped at 100%)
        equity_pct = min(Decimal(outs * 4), Decimal('100.00'))
    elif len(board_cards) == 4:
        # Turn: 1 card to come -> Rule of 2
        equity_pct = min(Decimal(outs * 2), Decimal('100.00'))
    else:
        # Preflop or River fallback
        equity_pct = Decimal('0.00')

    total_pot = pot_size + amount_to_call
    breakeven = (
        (amount_to_call / total_pot) * Decimal('100')
        if total_pot > 0
        else Decimal('0.00')
    )

    correct_action = 'C' if equity_pct >= breakeven else 'F'

    return {
        'outs': outs,
        'equity': round(equity_pct, 2),
        'breakeven_equity': round(breakeven, 2),
        'correct_action': correct_action,
    }


