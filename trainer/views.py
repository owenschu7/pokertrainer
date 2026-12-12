import random  # for generating random cards to save to puzzle
from decimal import \
    Decimal  # to use correct python decimals for floating point math

from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db.models import Avg, Count, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render

from .equity import calculate_equity_and_action
from .hand_history import POSTFLOP_ORDER, generate_hand_history
from .models import Puzzle, PuzzleAttempt

User = get_user_model()

# Create your views here.

# _user_stats (claude)
# builds every number the stats page and the home page dashboard need.
# nothing here is stored on the user: a score is a fact about one attempt
# (PuzzleAttempt.score), so a user's totals are always derived from their
# attempt rows. that way they can never go stale.
def _user_stats(user):
    # select_related('puzzle') JOINs the puzzle table in the same query, so the
    # template can read attempt.puzzle.* without firing one query per row.
    # the ordering (newest first) comes from PuzzleAttempt.Meta.
    attempts = list(
        PuzzleAttempt.objects
        .filter(user=user)
        .select_related('puzzle')
    )

    # a score is either 100 (right action) or 0 (wrong action), so the average
    # score doubles as an accuracy percentage
    played = len(attempts)
    won = sum(1 for attempt in attempts if attempt.score == 100)
    total_score = sum(attempt.score for attempt in attempts)

    summary = {
        'played': played,
        'won': won,
        'lost': played - won,
        'total_score': total_score,
        # guard against dividing by zero for a user who has not played yet
        'accuracy': round(total_score / played, 1) if played else 0,
    }

    # streaks are path-dependent - they depend on the order the games happened
    # in, which no single SQL aggregate can give us - so they are counted in
    # python over the attempts oldest-first (attempts is newest-first)
    best_streak = current_streak = 0
    for attempt in reversed(attempts):
        current_streak = current_streak + 1 if attempt.score == 100 else 0
        best_streak = max(best_streak, current_streak)
    summary['current_streak'] = current_streak
    summary['best_streak'] = best_streak

    return {
        'attempts': attempts,
        'summary': summary,
        'by_difficulty': _group_stats(
            user, 'puzzle__difficulty', dict(Puzzle.DIFFICULTY)
        ),
        'by_action': _group_stats(
            user, 'chosen_action', dict(Puzzle.ActionChoices.choices)
        ),
    }


# _group_stats (claude)
# one grouped breakdown (per difficulty, per action chosen, ...) built in SQL:
# values() + annotate() is a GROUP BY, so the database does the counting.
# note the .order_by(field) at the end - it is not just for sorting. without
# it django would keep PuzzleAttempt.Meta.ordering ('-created_at') and add
# created_at to the GROUP BY, which would split every row into its own group.
def _group_stats(user, field, labels):
    rows = (
        PuzzleAttempt.objects
        .filter(user=user)
        .values(field)
        .annotate(
            played=Count('id'),
            won=Count('id', filter=Q(score=100)),
            avg_score=Avg('score'),
        )
        .order_by(field)
    )

    return [
        {
            # labels maps the stored single letter ('M', 'F', ...) to the
            # human-readable choice text, the way get_FOO_display() would
            'label': labels.get(row[field], row[field]),
            'played': row['played'],
            'won': row['won'],
            'lost': row['played'] - row['won'],
            'accuracy': round(row['avg_score'], 1),
        }
        for row in rows
    ]


# HOME VIEW of the trainer home page (claude modified for stats)
# displays a dashboard for the users
# button to play a puzzle (calls generate_and_play_puzzle())
@login_required(login_url='/login/')
def trainer_home_view(request):
    stats = _user_stats(request.user)
    return render(request, 'trainer/trainer_home.html', {
        'summary': stats['summary'],
        # the home page only teases the three most recent games; the full
        # list lives on the stats page
        'recent_attempts': stats['attempts'][:3],
    })


# STATS VIEW - every game this user has played, plus their totals (claude)
@login_required(login_url='/login/')
def stats_view(request):
    return render(request, 'trainer/stats.html', _user_stats(request.user))


# builds a new instance of a puzzle, and redirects the to the game
@login_required(login_url='/login/')
def generate_and_play_puzzle(request):
    # the difficulty is chosen by the user on trainer_home.html and submitted
    # as part of the form POST. fall back to Medium if it's missing/invalid.
    chosen_difficulty = request.POST.get('difficulty', 'M')
    if chosen_difficulty not in Puzzle.DIFFICULTY:
        chosen_difficulty = 'M'

    if request.method == 'POST':
        # create a deck with 52 cards
        deck = []
        for r in '23456789TJQKA':
            for s in 'hdcs':
                card = f"{r}{s}"
                deck.append(card)
        # we only take 7 random cards. 2 for user, 5 for the board (some difficulties wont use all 7)
        dealt = random.sample(deck, 7) # randomly select 7 cards from the deck

        # give 2 cards to the user, the other 5 cards will be for the board
        hole_cards = sorted(dealt[0:2])

        #JSON representation for hand history.
        # we store everything we need to represent who bet, how much, what position they are in, and when.
        # it is stored as a python array of dictionaries
        # each item in the array (dictionary) in the array will hold an action for a player.
        # if a player is out (folded), we should not store any actions after the player
        # preflop will have 8 or more items associated with it
        # flop, turn, river will have a variable amount of items associated with it, depending on complexity of the actions
        # our app will use 6 players in every game because of position naming and simplicity
        # ex:
        # two players (SB, BB) must put in a blind before starting. SB puts 0.5, BB puts 1    (SB always puts half the BB)
        # the 'amount' is stored as 'big blinds' and converted to chips, 1 BB-> 10$ on the front end
        # we store the amounts in 'big blinds', and we can convert to whichever denomination the user chooses on the front end

        # positions explained:
        # SB - small blind
        # BB - big blind
        # UTG - under the gun
        # HJ - high jack
        # CO - cut off
        # BTN - button/dealer
        # after the round is over the positions rotate, if you were the SB you are now the BTN.
        # there are more names for positions with more than 6 people. we can later add more, or less

        # streets explained:
        # streets are the betting rounds; in each 'street' each player has a chance to check, raise, call, fold
        # pf - preflop    each player decides to bet after getting their two cards,
        #                 each player must call the BB, who automatically has to put up 1 BB
        #                 the first to make a decision is the 'UTG' as no decisons were made if you are SB, or BB, because those bets are automatically required
        # f - flop        3 cards get dealt on the board. each player gets to bet/call/check/raise
        #                 SB is the first to act
        # t - turn        +1 card gets dealt to the board, action starts with the SB
        # r - river       +1 card gets dealt to the board, action starts with the SB
        #                 after everyone bets, who ever is still in shows their cards and the highest hand wins

        # example of what we need to generate for each puzzle

        # player  position  street  action  amount  potsize
        # 6       SB        pf      blind   0.5     0.5
        # 1       BB        pf      blind   1       1.5
        # 2       UTG       pf      fold    0       1.5
        # 3       HJ        pf      raise   5       6.5
        # 4       CO        pf      call    5       11.5
        # 5       BTN       pf      call    5       16.5
        # 6       SB        pf      call    5       21
        # 1       SB        pf      fold    0       21
        # 6       SB        f       check   0       21
        # 1       BB        f       check   0       21
        # 2       UTG       f       check   0       21
        # 3       HJ        f       bet     2       23
        # 4       CO        f       (decision will be made here if the user is playing as player 4 and difficulty is medium)

        # we just need to generate a random senario (like the one above) up until the a spot where the user should make a decision
        # in easy/hard difficulty this will look the same but different in when we decide the player acts. hard -> later in the game. easy -> early in the game
        # side note: easy difficulty can just be training for deciding to go in with good starting cards, and different equations can be used to measure success

        # after we do that we can run an algorithm to check how many 'outs' we have
        # we then can calculate the equity we have in the game. (using thoes 'outs')
        # we also must calculate the breakeven equity of the last bet

        # after the user makes a decision, (this should be in a different function)
        # we then see if the breakeven equity is right to call.
        # we apply a score out of 100 to the decision.
        # if the decision was bad it gets 0/100
        # if the decision was good it gets 100/100
        # we need to figure out how to rank a good call, this part can be tricky
        # we also can make an algorithm that ranks users. bad users will hover around 0, good users will have a higher score
        # bad users score should increase by more when they 'win'. but go down a little when they 'lose'
        # good users score should increase by a little when they 'win' and go down by a lot if they 'lose'
        # theres a better explaination for that somewhere else
 
        if chosen_difficulty == 'E':
            # Easy - Preflop, no cards on the board
            board_cards = []
        elif chosen_difficulty == 'M':
            # medium - Flop, 3 cards on the board
            board_cards = sorted(dealt[2:5])
        else:
            # Hard - All 5 cards on the board
            board_cards = sorted(dealt[2:7])
                   
        #INFO:
        # this is where we generate a random puzzle based on the difficulty
        # the difficulties will have a lot in common except for the complexity of the hand
        # we dont determine the other players hand (their cards) nor do we increase/decrease the bet sizes they make because they have good hands.
        # instead we focus on something called 'breakeven equity'
        #   breakeven equity: a simple equation that returns a percentage based on peoples bet
        #   - this percentage tells us how much probability of getting another card to improve our hand is needed to make +EV calling decisions
        #   - ex: breakeven equity = 8%
        #         - if we have a 20% chance of getting a card to make a flush
        #         > then we should call because 8 < 20
        #         - if we have a 4% chance of getting a card to make a three of a kind
        #         > then we should fold because 8 > 4
        #
        #  this is a good skill to have in poker; to figure out these numbers fast. This is what we are 'training'
        #  we are not training to read the opponents range, nor figure out complex psycological 'reads' on the players.

        # generate_hand_history is in (hand_history.py)
        scenario = generate_hand_history(chosen_difficulty)
        # calculate_equity_and_action is in (equity.py)
        result = calculate_equity_and_action(
            hole_cards=hole_cards,
            board_cards=board_cards,
            pot_size=scenario['pot_size'],
            amount_to_call=scenario['amount_to_call'],
            difficulty=chosen_difficulty,
        )

        new_puzzle = Puzzle.objects.create(
            hole_card_1 = hole_cards[0],
            hole_card_2 = hole_cards[1],
            board_cards = board_cards,
            hero_position = scenario['hero_position'],
            hero_player = scenario['hero_player'],
            hand_history = scenario['hand_history'],
            pot_size = scenario['pot_size'],
            amount_to_call = scenario['amount_to_call'],
            equity = result['equity'],
            correct_action = result['correct_action'],
            difficulty = chosen_difficulty,
        )

        # redirect the users browser url to /trainer/{id} in urls.py
        # each puzzle is unique, and can be played by other users
        return redirect('view_puzzle', puzzle_id=new_puzzle.id)
    else:
        return redirect('trainer')

# ai suggested
# which street's actions should be shown on the table itself, per difficulty.
# this is the street immediately leading up to the hero's decision point
# (mirrors the target_street mapping in hand_history.generate_hand_history)
CURRENT_STREET_BY_DIFFICULTY = {'E': 'pf', 'M': 'f', 'H': 'r'}

# ai suggested
# maps the 5 non-hero positions to the UI's fixed seat slots, going
# clockwise around the table starting from the seat to hero's left
UI_SEAT_SLOTS = ['left_2', 'left_1', 'dealer', 'right_1', 'right_2']

# ai suggested
# assigns each non-hero position a player number (1-5), going clockwise
# starting from the seat to hero's left, so "Player 1" is always the
# player seated directly to the user's left regardless of their position
def _position_player_numbers(hero_position):
    start = POSTFLOP_ORDER.index(hero_position)
    rotated_positions = POSTFLOP_ORDER[start + 1:] + POSTFLOP_ORDER[:start]
    return {position: number for number, position in enumerate(rotated_positions, start=1)}


# ai suggested
def _build_seats(puzzle, position_numbers):
    folded_positions = {
        action['position'] for action in puzzle.hand_history if action['action'] == 'fold'
    }
    rotated_positions = sorted(position_numbers, key=position_numbers.get)

    # only show bet/call/raise/etc. badges for the street leading up to the
    # hero's decision (e.g. medium hides preflop action, showing flop bets instead)
    current_street = CURRENT_STREET_BY_DIFFICULTY.get(puzzle.difficulty, 'f')
    street_actions_by_position = {}
    for action in puzzle.hand_history:
        if action['street'] == current_street:
            street_actions_by_position.setdefault(action['position'], []).append(action)

    return {
        slot: {
            'position': position,
            'folded': position in folded_positions,
            'number': position_numbers[position],
            # ordered list of this street's actions for this seat; a player who
            # acts more than once on the street (e.g. bets, then calls a raise)
            # gets each action stacked below the previous one on the table
            'street_actions': street_actions_by_position.get(position, []),
        }
        for slot, position in zip(UI_SEAT_SLOTS, rotated_positions)
    }


@login_required(login_url='/login/')
def view_puzzle(request, puzzle_id):
    # safely exit on a nonexistant puzzle
    puzzle = get_object_or_404(Puzzle, id=puzzle_id)

    # Check if this user has already answered this puzzle
    attempt = PuzzleAttempt.objects.filter(user=request.user, puzzle=puzzle).first()

    if request.method == 'POST' and attempt is None:
        chosen_action = request.POST.get('action')

        # Only accept valid choices ('F', 'C', 'R')
        if chosen_action in Puzzle.ActionChoices.values:
            score = 100 if chosen_action == puzzle.correct_action else 0

            PuzzleAttempt.objects.create(
                user=request.user,
                puzzle=puzzle,
                chosen_action=chosen_action,
                score=score,
            )

        # Redirect back to GET so refreshing the page doesn't re-submit the form
        return redirect('view_puzzle', puzzle_id=puzzle.id)

    position_numbers = _position_player_numbers(puzzle.hero_position)
    hand_history = [
        {**action, 'player_number': position_numbers.get(action['position'])}
        for action in puzzle.hand_history
    ]

    context = {
        'puzzle': puzzle,
        'attempt': attempt,
        'seats': _build_seats(puzzle, position_numbers),
        'hand_history': hand_history,
    }
    return render(request, 'trainer/play_puzzle.html', context)

# Scoreboard - every player is ranked by total score
# runs one GROUP BY query over all the users
# only shows players who have played 5 games or more
@login_required(login_url='/login/')
def scoreboard_view(request):
    rows = (
        User.objects
        .annotate(
            played=Count('attempts'),
            won=Count('attempts', filter=Q(attempts__score=100)),
            total_score=Sum('attempts__score'),
            accuracy=Avg('attempts__score'),
        )
        .filter(played__gte=5)
        .order_by('-total_score', '-accuracy', 'username')[:25]
    )
    return render(request, 'trainer/scoreboard.html', {'rows': rows})








