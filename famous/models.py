from django.db import models


class PositionChoices(models.TextChoices):
    SB = 'SB', 'Small Blind'
    BB = 'BB', 'Big Blind'
    UTG = 'UTG', 'Under the Gun'
    UTG1 = 'UTG+1', 'Under the Gun +1'
    UTG2 = 'UTG+2', 'Under the Gun +2'
    LJ = 'LJ', 'Lojack'
    HJ = 'HJ', 'Hijack'
    CO = 'CO', 'Cutoff'
    BTN = 'BTN', 'Button'


class StreetChoices(models.TextChoices):
    PREFLOP = 'PRE', 'Preflop'
    FLOP = 'FLP', 'Flop'
    TURN = 'TRN', 'Turn'
    RIVER = 'RIV', 'River'


class ActionChoices(models.TextChoices):
    FOLD = 'F', 'Fold'
    CHECK = 'X', 'Check'
    CALL = 'C', 'Call'
    BET = 'B', 'Bet'
    RAISE = 'R', 'Raise'
    ALL_IN = 'A', 'All-In'


class FamousHand(models.Model):
    title = models.CharField(
        max_length=150,
        help_text="e.g., Tom Dwan vs. Phil Ivey - Million Dollar Pot"
    )
    event_name = models.CharField(max_length=150, blank=True, help_text="e.g., High Stakes Poker Season 6")
    year = models.PositiveSmallIntegerField(null=True, blank=True)

    small_blind = models.DecimalField(max_digits=10, decimal_places=2)
    big_blind = models.DecimalField(max_digits=10, decimal_places=2)

    # Community cards split by street for easy step-by-step reveal
    flop_1 = models.CharField(max_length=2, blank=True, help_text="e.g., Ts for 10 of spades")
    flop_2 = models.CharField(max_length=2, blank=True)
    flop_3 = models.CharField(max_length=2, blank=True)
    turn_card = models.CharField(max_length=2, blank=True)
    river_card = models.CharField(max_length=2, blank=True)

    description = models.TextField(blank=True, help_text="Context or breakdown of the hand")
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def flop_cards(self):
        return [c for c in [self.flop_1, self.flop_2, self.flop_3] if c]

    def __str__(self):
        return f"{self.title} ({self.year})" if self.year else self.title


class HandPlayer(models.Model):
    hand = models.ForeignKey(
        FamousHand,
        on_delete=models.CASCADE,
        related_name='players'
    )
    name = models.CharField(max_length=100, help_text="e.g., Phil Ivey")
    position = models.CharField(max_length=5, choices=PositionChoices.choices)
    starting_stack = models.DecimalField(max_digits=12, decimal_places=2)

    # Every player gets 2 hole cards
    hole_card_1 = models.CharField(max_length=2, blank=True, help_text="e.g., Ah")
    hole_card_2 = models.CharField(max_length=2, blank=True, help_text="e.g., Kd")

    # Marks which player the user is playing as
    is_hero = models.BooleanField(default=False)

    class Meta:
        unique_together = ('hand', 'position')

    def __str__(self):
        hero_tag = " [HERO]" if self.is_hero else ""
        return f"{self.name} ({self.position}){hero_tag}"


class HandAction(models.Model):
    hand = models.ForeignKey(
        FamousHand,
        on_delete=models.CASCADE,
        related_name='actions'
    )
    player = models.ForeignKey(
        HandPlayer,
        on_delete=models.CASCADE,
        related_name='actions'
    )
    step_order = models.PositiveSmallIntegerField(
        help_text="Sequence number (1, 2, 3...) to step through the hand"
    )
    street = models.CharField(max_length=3, choices=StreetChoices.choices)
    action = models.CharField(max_length=1, choices=ActionChoices.choices)
    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        help_text="Bet, call, or raise amount (0 for fold/check)"
    )

    # Optional: pause the replay here to quiz the user on what the hero did
    is_decision_point = models.BooleanField(
        default=False,
        help_text="Check this if the user must guess this action before continuing"
    )
    commentary = models.TextField(blank=True, help_text="Optional note shown after this action")

    class Meta:
        ordering = ['step_order']
        unique_together = ('hand', 'step_order')

    def __str__(self):
        return f"Step {self.step_order} [{self.get_street_display()}]: {self.player.name} {self.get_action_display()} {self.amount}"
