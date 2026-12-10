from pathlib import Path

CONTENT_DIR = Path(__file__).resolve().parent / 'content'

LESSONS = [
    (1, 'how-a-hand-works', "How a Hand of Hold'em Works"),
    (2, 'hand-rankings', 'Hand Rankings'),
    (3, 'plus-ev', 'Good Decisions vs. Good Results (+EV)'),
    (4, 'pot-odds', 'Pot Odds'),
    (5, 'counting-outs', 'Counting Outs'),
    (6, 'equity-rule-of-2-and-4', 'Equity and the Rule of 2 and 4'),
    (7, 'breakeven-equity', 'Breakeven Equity: Putting It Together'),
]


def load_lessons(Lesson):
    for order, slug, title in LESSONS:
        body = (CONTENT_DIR / f'{slug}.html').read_text(encoding='utf-8')
        Lesson.objects.update_or_create(
            slug=slug,
            defaults={'order': order, 'title': title, 'body': body},
        )
