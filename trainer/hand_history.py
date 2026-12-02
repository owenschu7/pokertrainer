# ai generated file.
# functions for generating hand history
# used in ./views.py
import random
from decimal import Decimal

POSITIONS = ['SB', 'BB', 'UTG', 'HJ', 'CO', 'BTN']
PREFLOP_ORDER = ['UTG', 'HJ', 'CO', 'BTN', 'SB', 'BB']
POSTFLOP_ORDER = ['SB', 'BB', 'UTG', 'HJ', 'CO', 'BTN']

def _pick_bet_size(pot_size, difficulty):
    """Returns a bet size in big blinds (BBs) scaled to the difficulty."""
    if difficulty == 'E':
        # Clean whole numbers for fast mental math
        return float(random.choice([2, 3, 4, 5]))
    elif difficulty == 'M':
        # Common pot fractions (1/3, 1/2, 2/3, full pot), rounded to whole BBs
        fraction = random.choice([0.33, 0.5, 0.67, 1.0])
        return max(1.0, float(round(pot_size * fraction)))
    else:
        # More granular bet sizes on Hard
        fraction = random.choice([0.25, 0.4, 0.6, 0.75, 1.25])
        return max(1.0, round(pot_size * fraction, 1))


def generate_hand_history(difficulty='M'):
    """
    Simulates a 6-max poker hand up to the hero's decision point.

    Returns a dict ready for Puzzle.objects.create():
      - hand_history: list of action dicts (JSON-serializable)
      - hero_player: int (1-6)
      - hero_position: str ('SB', 'BB', 'UTG', 'HJ', 'CO', or 'BTN')
      - pot_size: Decimal (in BBs)
      - amount_to_call: Decimal (in BBs)
    """
    # Randomly assign seats 1-6 to the 6 positions
    seats = list(range(1, 7))
    random.shuffle(seats)
    pos_to_player = dict(zip(POSITIONS, seats))

    # Map difficulty to the street where the user makes their decision
    target_street = {'E': 'pf', 'M': 'f', 'H': 'r'}.get(difficulty, 'f')
    streets_to_play = {
        'pf': ['pf'],
        'f': ['pf', 'f'],
        'r': ['pf', 'f', 't', 'r'],
    }[target_street]

    # On Easy (preflop), put Hero in later position so they cleanly face action
    hero_pos = (
        random.choice(['HJ', 'CO', 'BTN'])
        if target_street == 'pf'
        else random.choice(POSITIONS)
    )
    hero_player = pos_to_player[hero_pos]

    hand_history = []
    active_positions = set(POSITIONS)
    pot_size = 0.0

    def record(pos, street, action, amount):
        nonlocal pot_size
        pot_size = round(pot_size + amount, 2)
        hand_history.append({
            'player': pos_to_player[pos],
            'position': pos,
            'street': street,
            'action': action,
            'amount': round(amount, 2),
            'potsize': pot_size,
        })

    # --- 1. POST BLINDS ---
    street_contrib = {pos: 0.0 for pos in POSITIONS}
    street_contrib['SB'] = 0.5
    record('SB', 'pf', 'blind', 0.5)
    street_contrib['BB'] = 1.0
    record('BB', 'pf', 'blind', 1.0)
    current_bet = 1.0

    # --- 2. SIMULATE STREETS ---
    for street in streets_to_play:
        is_target = (street == target_street)

        if street != 'pf':
            street_contrib = {pos: 0.0 for pos in POSITIONS}
            current_bet = 0.0

        order = PREFLOP_ORDER if street == 'pf' else POSTFLOP_ORDER
        acting_order = [p for p in order if p in active_positions]
        bet_placed_on_target = (street == 'pf')  # BB counts as the initial bet preflop

        # Pass 1: Initial round of betting
        for pos in acting_order:
            if pos not in active_positions:
                continue

            to_call = round(current_bet - street_contrib[pos], 2)

            # Stop as soon as it's Hero's turn on the target street facing a bet
            if is_target and pos == hero_pos and to_call > 0:
                return {
                    'hand_history': hand_history,
                    'hero_player': hero_player,
                    'hero_position': hero_pos,
                    'pot_size': Decimal(str(pot_size)),
                    'amount_to_call': Decimal(str(to_call)),
                }

            # Hero's automated actions before the decision point
            if pos == hero_pos:
                if to_call == 0:
                    record(pos, street, 'check', 0.0)
                else:
                    street_contrib[pos] += to_call
                    record(pos, street, 'call', to_call)
                continue

            # Villain actions (always keep at least 1 opponent in the hand)
            can_fold = len(active_positions) > 2

            if to_call == 0:
                should_bet = (
                    (is_target and not bet_placed_on_target)
                    or random.random() < 0.45
                )
                if should_bet:
                    bet_size = _pick_bet_size(pot_size, difficulty)
                    current_bet = bet_size
                    street_contrib[pos] += bet_size
                    bet_placed_on_target = True
                    record(pos, street, 'bet', bet_size)
                else:
                    record(pos, street, 'check', 0.0)
            else:
                roll = random.random()
                if can_fold and roll < 0.40:
                    active_positions.remove(pos)
                    record(pos, street, 'fold', 0.0)
                elif roll < 0.80 or current_bet >= 12.0:
                    street_contrib[pos] += to_call
                    record(pos, street, 'call', to_call)
                else:
                    raise_to = round(current_bet * random.choice([2.5, 3.0]), 1)
                    added = round(raise_to - street_contrib[pos], 2)
                    current_bet = raise_to
                    street_contrib[pos] = raise_to
                    record(pos, street, 'raise', added)

        # Pass 2: Wrap around for players who checked/called before a bet or raise
        for pos in acting_order:
            if pos not in active_positions:
                continue

            to_call = round(current_bet - street_contrib[pos], 2)
            if to_call <= 0:
                continue

            # Stop if action wrapped back around to Hero on the target street
            if is_target and pos == hero_pos:
                return {
                    'hand_history': hand_history,
                    'hero_player': hero_player,
                    'hero_position': hero_pos,
                    'pot_size': Decimal(str(pot_size)),
                    'amount_to_call': Decimal(str(to_call)),
                }

            # Close out the street for remaining players
            if pos == hero_pos or len(active_positions) <= 2 or random.random() < 0.65:
                street_contrib[pos] += to_call
                record(pos, street, 'call', to_call)
            else:
                active_positions.remove(pos)
                record(pos, street, 'fold', 0.0)

    # Safety fallback if everyone checked through on the target street
    return generate_hand_history(difficulty)
