from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, render

from .models import FamousHand, StreetChoices

# the streets in the order they are dealt. the index of a street in this list
# is used both to decide how much of the board is face up and to tell which
# street the replay has reached.
STREET_SEQUENCE = [
    StreetChoices.PREFLOP,
    StreetChoices.FLOP,
    StreetChoices.TURN,
    StreetChoices.RIVER,
]

# the order players sit around a (up to) 9 handed table. used to seat the
# non-hero players clockwise starting from the hero's left, so the table
# reads the same way it would in a real hand.
TABLE_ORDER = ['SB', 'BB', 'UTG', 'UTG+1', 'UTG+2', 'LJ', 'HJ', 'CO', 'BTN']

# the fixed seat slots trainer.css positions around the table (the same ones
# play_puzzle.html uses). the hero always gets 'seat-user' at the bottom, so
# only the other five are handed out here. which slots are used depends on how
# many opponents there are, so a heads up hand puts the one opponent across
# the table instead of off in a corner.
SEAT_SLOTS_BY_OPPONENT_COUNT = {
    1: ['dealer'],
    2: ['left_1', 'right_1'],
    3: ['left_1', 'dealer', 'right_1'],
    4: ['left_2', 'left_1', 'right_1', 'right_2'],
    5: ['left_2', 'left_1', 'dealer', 'right_1', 'right_2'],
}


# how much of the board is face up once the replay has reached `street`
def _board_cards(hand, street):
    reached = STREET_SEQUENCE.index(street)

    cards = list(hand.flop_cards) if reached >= 1 else []
    if reached >= 2 and hand.turn_card:
        cards.append(hand.turn_card)
    if reached >= 3 and hand.river_card:
        cards.append(hand.river_card)
    return cards


# seats every non-hero player, newest action first in each seat's badge stack
def _build_seats(hero, players, played_actions, current_street):
    opponents = [player for player in players if player != hero]

    # sort the opponents clockwise starting from the seat on the hero's left.
    # positions the TABLE_ORDER doesn't know about fall to the end instead of
    # raising, so a hand saved with an odd position still renders.
    hero_index = TABLE_ORDER.index(hero.position) if hero.position in TABLE_ORDER else 0
    clockwise = TABLE_ORDER[hero_index + 1:] + TABLE_ORDER[:hero_index]
    opponents.sort(
        key=lambda player: clockwise.index(player.position)
        if player.position in clockwise else len(clockwise)
    )

    # only five seats exist on the table, so anyone past that is left off the
    # felt (they are still listed in the side panel)
    slots = SEAT_SLOTS_BY_OPPONENT_COUNT.get(
        len(opponents), SEAT_SLOTS_BY_OPPONENT_COUNT[5]
    )

    folded_players = {
        action.player_id for action in played_actions if action.action == 'F'
    }

    return [
        {
            'slot': slot,
            'player': player,
            'folded': player.id in folded_players,
            # only this street's actions get a badge on the table, the same way
            # play_puzzle.html shows the action leading up to the decision
            'street_actions': [
                action for action in played_actions
                if action.player_id == player.id and action.street == current_street
            ],
        }
        for slot, player in zip(slots, opponents)
    ]


@login_required(login_url="/login/")
def famous_home_view(request):
    hands = FamousHand.objects.all().order_by("-created_at")
    return render(request, "famous/famous_home.html", {"hands": hands})


# REPLAY VIEW - steps through one famous hand, one HandAction at a time.
#
# the step lives in the query string (?step=N) rather than the session, so the
# "next" button is a plain link, the browser's back button rewinds the hand and
# a link to any point in the replay can be shared. step 0 is the hand before
# anyone has acted; step N means the first N actions have been played.
@login_required(login_url="/login/")
def famous_hand_detail(request, hand_id):
    hand = get_object_or_404(
        FamousHand.objects.prefetch_related('players'), id=hand_id
    )

    actions = list(hand.actions.select_related('player'))
    players = list(hand.players.all())
    total_steps = len(actions)

    # a missing, non-numeric or out of range ?step= falls back to the start of
    # the hand instead of 500ing
    try:
        step = int(request.GET.get('step', 0))
    except (TypeError, ValueError):
        step = 0
    step = max(0, min(step, total_steps))

    played_actions = actions[:step]
    last_action = played_actions[-1] if played_actions else None
    next_action = actions[step] if step < total_steps else None

    # the board is revealed up to the street of the action just played, so the
    # flop only appears once the replay steps into the flop's betting
    current_street = last_action.street if last_action else StreetChoices.PREFLOP

    # the hero is whoever is flagged in the admin; fall back to the first
    # player so a hand saved without a hero still has a bottom seat
    hero = next((player for player in players if player.is_hero), None)
    if hero is None and players:
        hero = players[0]

    hero_street_actions = [
        action for action in played_actions
        if hero is not None and action.player_id == hero.id
        and action.street == current_street
    ]

    context = {
        'hand': hand,
        'hero': hero,
        'players': players,
        'seats': _build_seats(hero, players, played_actions, current_street)
                 if hero else [],
        'board_cards': _board_cards(hand, current_street),
        # every amount played so far; the model stores what each action put
        # into the pot, so the running pot is just their sum
        'pot_size': sum(action.amount for action in played_actions),
        'hero_street_actions': hero_street_actions,
        'played_actions': played_actions,
        'last_action': last_action,
        'next_action': next_action,
        'current_street': current_street,
        # nobody's hole cards but the hero's are shown while the hand is still
        # being played; everything goes face up once the replay reaches the end
        'reveal_hole_cards': next_action is None and total_steps > 0,
        'step': step,
        'total_steps': total_steps,
        'next_step': step + 1,
        'previous_step': step - 1,
        'is_complete': next_action is None and total_steps > 0,
    }
    return render(request, "famous/famous_hand_detail.html", context)
