HANDS = [
    {
        'title': 'Jonny Chan vs Erik Seidel',
        'event_name': 'WSOP Main Event',
        'year': 1988,
        'small_blind': '10000.00',
        'big_blind': '20000.00',
        'flop_1': 'Qs',
        'flop_2': 'Th',
        'flop_3': '8d',
        'turn_card': '2s',
        'river_card': '6d',
        'description': '',
        'players': [
            {
                'name': 'Johnny Chan',
                'position': 'SB',
                'starting_stack': '1375000.00',
                'hole_card_1': 'Jc',
                'hole_card_2': '9c',
                'is_hero': True,
            },
            {
                'name': 'Erik Seidel',
                'position': 'BB',
                'starting_stack': '275000.00',
                'hole_card_1': 'Qc',
                'hole_card_2': '7h',
                'is_hero': False,
            },
        ],
        # (step_order, player position, street, action, amount, commentary)
        'actions': [
            (1, 'SB', 'PRE', 'B', '10000.00', 'Small Blind'),
            (2, 'BB', 'PRE', 'B', '20000.00', 'Big Blind'),
            (3, 'SB', 'PRE', 'C', '10000.00', 'Called the big blind'),
            (4, 'BB', 'PRE', 'X', '0.00', 'Checked.'),
            (5, 'BB', 'FLP', 'X', '0.00', ''),
            (6, 'SB', 'FLP', 'B', '40000.00', ''),
            (7, 'BB', 'FLP', 'R', '50000.00', 'Raised to 90,000'),
            (8, 'SB', 'FLP', 'C', '90000.00', 'Called'),
            (9, 'BB', 'TRN', 'X', '0.00', ''),
            (10, 'SB', 'TRN', 'X', '0.00', ''),
            (11, 'BB', 'RIV', 'A', '185000.00', 'Erik Seidel goes all in with a pair of Queens.'),
            (12, 'SB', 'RIV', 'C', '185000.00',
             'Johnny Chan calls the all-in, and wins the 1988 WSOP Main Event with a straight.'),
        ],
    },
]


def load_hands(FamousHand, HandPlayer, HandAction):
    for entry in HANDS:
        players = entry['players']
        actions = entry['actions']
        hand_fields = {k: v for k, v in entry.items() if k not in ('title', 'players', 'actions')}

        hand, _ = FamousHand.objects.update_or_create(
            title=entry['title'],
            defaults=hand_fields,
        )

        by_position = {}
        for player in players:
            position = player['position']
            obj, _ = HandPlayer.objects.update_or_create(
                hand=hand,
                position=position,
                defaults={k: v for k, v in player.items() if k != 'position'},
            )
            by_position[position] = obj

        for step_order, position, street, action, amount, commentary in actions:
            HandAction.objects.update_or_create(
                hand=hand,
                step_order=step_order,
                defaults={
                    'player': by_position[position],
                    'street': street,
                    'action': action,
                    'amount': amount,
                    'commentary': commentary,
                },
            )
