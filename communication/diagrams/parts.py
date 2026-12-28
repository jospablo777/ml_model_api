"""The pieces that several diagrams share."""

from canvas import width_of

# "Could I have enchiladas?" The last sign is a Japanese one, and Ruff takes it for a mistake
JAPANESE_ORDER = "エンチラーダをいただけますか？"  # noqa: RUF001


def ticket(c, x, y, text, turn=-3):
    """The paper where the waiter writes the order, with its torn edge."""
    teeth = round((width_of(text, 17, 600) + 36) / 12)
    side = teeth * 6
    with c.group(x, y, turn=turn):
        c.path(f"M{-side} 22V-26H{side}V22{'l-6 6l-6 -6' * teeth}Z", "page", "ink", 2.2)
        c.text(0, 3, text, 17, 600)


def step(c, x, y, width, lines, fill="panel node", height=80, **options):
    """A box inside of a dark panel, with its center in x, y."""
    c.box(x - width / 2, y - height / 2, width, height, fill)
    c.lines(x, y, lines, 16, 1.3, **{"weight": 550, "color": "on panel"} | options)


def code(c, x, y, lines, size=14, space=19):
    """Some lines of code. Each one can have its own color."""
    for number, line in enumerate(lines):
        words, color = line if isinstance(line, tuple) else (line, "ink")
        indent = (len(words) - len(words.lstrip())) * size * 0.6
        words = words.lstrip()
        c.text(x + indent, y + number * space, words, size, 450, color, "start", "code")


def question(c, x, y, lines, wide=98, tall=70):
    """A question with two answers."""
    c.path(
        f"M{x - wide} {y}L{x} {y - tall}L{x + wide} {y}L{x} {y + tall}Z",
        "panel node",
        "on panel amber",
        2.5,
    )
    c.lines(x, y, lines, 16, 1.25, weight=600, color="on panel")
