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


# Rough chance that an already-made hand of each tier is still the best hand
# at showdown. count_outs() only measures the chance of IMPROVING, which is
# the right question for a drawing hand and the wrong one for a made hand: a
# flopped straight has almost nothing left to improve to, so an outs-based
# number would call it 0% equity and tell the user to fold it. These act as a
# floor under the outs number so a made hand is never valued at zero.
# They are deliberate approximations - this app grades pot-odds decisions, it
# does not try to model what the opponents are actually holding.
MADE_HAND_EQUITY = {
    1: Decimal('48'),   # one pair
    2: Decimal('70'),   # two pair
    3: Decimal('82'),   # three of a kind
    4: Decimal('88'),   # straight
    5: Decimal('93'),   # flush
    6: Decimal('97'),   # full house
    7: Decimal('99'),   # four of a kind
}

# A raise is only the right answer when Hero has already MADE a hand that is
# clearly best AND is beating the price by a wide margin. Both have to hold.
# The raise is deliberately judged on made-hand equity rather than total
# equity: a big draw can show 60% through the Rule of 4, but count_outs()
# treats every tier improvement as a full out (pairing a 2 counts the same as
# hitting the flush), so draw numbers are too soft to raise on. Semi-bluffing
# a draw is a more advanced idea than this trainer is grading anyway.
RAISE_EQUITY_FLOOR = Decimal('60')    # the made hand must be the clear favourite
RAISE_ODDS_MULTIPLE = Decimal('2')    # and be beating the price by 2x

GOOD_STARTING_HANDS = {
    'AA', 'KK', 'QQ', 'JJ', 'TT', '99', '88', '77', '66',
    'AKs', 'AQs', 'AJs', 'ATs', 'KQs', 'KJs', 'KTs', 'QJs', 'QTs', 'JTs', 'T9s',
    'AKo', 'AQo', 'AJo', 'KQo',
}


def _starting_hand_name(hole_cards):
    high, low = sorted(hole_cards, key=lambda card: RANK_VALUE[card[0]], reverse=True)
    if high[0] == low[0]:
        return high[0] + low[0]
    return high[0] + low[0] + ('s' if high[1] == low[1] else 'o')


def made_hand_equity(hole_cards, board_cards):
    """
    Returns the floor equity for the hand Hero has already made, or 0 if Hero
    has not made anything his own cards are responsible for.
    """
    if not board_cards:
        # preflop: there is no made hand yet
        return Decimal('0')

    hero_tier = _hand_tier(hole_cards + board_cards)

    # the board on its own counts for nothing. without this check a hero
    # holding 2c 7h on a Kd Kh 4s board would read as "one pair" and be
    # credited for a pair that every other player at the table also has.
    if hero_tier <= _hand_tier(board_cards):
        return Decimal('0')

    return MADE_HAND_EQUITY.get(hero_tier, Decimal('0'))


def calculate_equity_and_action(hole_cards, board_cards, pot_size, amount_to_call, difficulty='M'):
    """
    Calculates Hero's approximate equity (%) and compares it against breakeven
    equity to return 'R' (raise), 'C' (call) or 'F' (fold).

    Equity is the better of two estimates:
      - drawing equity, from the outs count via the Rule of 4 / Rule of 2
      - the made-hand floor, for a hand that is already good
    Taking the max means a draw is valued on what it can become and a made
    hand on what it already is, instead of every made hand reading as 0%.
    """
    if difficulty == 'E':
        in_range = _starting_hand_name(hole_cards) in GOOD_STARTING_HANDS
        return {
            'outs': None,
            'equity': None,
            'breakeven_equity': None,
            'correct_action': 'C' if in_range else 'F',
        }

    outs = count_outs(hole_cards, board_cards)

    if len(board_cards) == 3:
        # Flop: 2 cards to come -> Rule of 4 (capped at 100%)
        draw_equity = min(Decimal(outs * 4), Decimal('100.00'))
    elif len(board_cards) == 4:
        # Turn: 1 card to come -> Rule of 2
        draw_equity = min(Decimal(outs * 2), Decimal('100.00'))
    else:
        # Preflop (no board yet) and the river (no cards left to come) have
        # no drawing equity. On the river the made-hand floor below is the
        # whole story; preflop there is nothing to measure at all.
        draw_equity = Decimal('0.00')

    made_equity = made_hand_equity(hole_cards, board_cards)
    equity_pct = max(draw_equity, made_equity)

    total_pot = pot_size + amount_to_call
    breakeven = (
        (amount_to_call / total_pot) * Decimal('100')
        if total_pot > 0
        else Decimal('0.00')
    )

    if made_equity >= RAISE_EQUITY_FLOOR and made_equity >= breakeven * RAISE_ODDS_MULTIPLE:
        correct_action = 'R'
    elif equity_pct >= breakeven:
        correct_action = 'C'
    else:
        correct_action = 'F'

    return {
        'outs': outs,
        'equity': round(equity_pct, 2),
        'breakeven_equity': round(breakeven, 2),
        'correct_action': correct_action,
    }


