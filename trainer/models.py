from decimal import Decimal
from django.conf import settings
from django.db import models

# Create your models here.
class Puzzle(models.Model):
    # lets just implement medium first
    DIFFICULTY = {
        "E": "EASY - Preflop",
        "M": "MEDIUM - Flop",
        "H": "HARD - River",
    }
    difficulty = models.CharField(max_length=1, choices=DIFFICULTY, default="M")

    hole_card_1 = models.CharField(max_length=2, help_text="Ts for 10 of spades")
    hole_card_2 = models.CharField(max_length=2, help_text="Kd for King of Diamonds")

    board_cards = models.JSONField(
        default=list,
        help_text="Enter as a list of strings -> '2s', 'Jd', 'Tc' "
    )

    pot_size = models.DecimalField(max_digits=10, decimal_places=2)
    amount_to_call = models.DecimalField(max_digits=10, decimal_places=2)
    equity = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)

    class ActionChoices(models.TextChoices):
        FOLD = 'F', 'Fold'
        CALL = 'C', 'Call'
        RAISE = 'R', 'Raise'

    correct_action = models.CharField(
        max_length=1,
        choices=ActionChoices.choices,
        default=ActionChoices.FOLD
    )

    # positions
    class PositionChoices(models.TextChoices):
        SB = 'SB', 'Small Blind'
        BB = 'BB', 'Big Blind'
        UTG = 'UTG', 'Under the Gun'
        HJ = 'HJ', 'Hijack'
        CO = 'CO', 'Cutoff'
        BTN = 'BTN', 'Button'

    hero_position = models.CharField(
        max_length=3,
        choices=PositionChoices.choices,
        default=PositionChoices.BTN,
    )
    hero_player = models.PositiveSmallIntegerField(default=1)

    # hand_history JSON Field to store the generated predetermined poker game
    hand_history = models.JSONField(default=list)


    # many to many field to link users to completed puzzles
    completed_by = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        through='PuzzleAttempt',
        related_name='completed_puzzles',
        blank=True,
    )

    @property
    def breakeven_equity(self):
        """Returns the required equity percentage to profitably call."""
        if self.difficulty == 'E':
            return None
        total_pot = self.pot_size + self.amount_to_call
        if total_pot == 0:
            return Decimal('0.00')
        return round((self.amount_to_call / total_pot) * Decimal('100'), 2)

    def __str__(self):
        return f"Puzzle {self.id}: {self.hole_card_1}, {self.hole_card_2} on board {self.board_cards}"

    
# through model linking a User to a Puzzle while storing info about the puzzle
# lets us differentiate between the actual puzzle, and the users who played it
# this is where we can access the users score in their stats or the leaderboard page
class PuzzleAttempt(models.Model):
    # related_name lets us walk the link backwards from a user:
    # request.user.attempts.all() -> every attempt this user has made.
    # without it django would name the accessor 'puzzleattempt_set'
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='attempts',
    )
    puzzle = models.ForeignKey(Puzzle, on_delete=models.CASCADE, related_name='attempts')
    chosen_action = models.CharField(max_length=1, choices=Puzzle.ActionChoices.choices)
    score = models.PositiveSmallIntegerField(default=0)  # 0 to 100
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'puzzle')  # One graded attempt per user per puzzle
        # newest attempt first, so the stats page's game list is already in the
        # order we want to show it (most recent game at the top)
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user} - Puzzle {self.puzzle.id} ({self.score}/100)"



