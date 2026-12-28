"""
The people and the food of our restaurant.

The people are drawings of Irasutoya, and irasutoya/README.md has the link to each one. Each
function draws around the point 0, 0 of the canvas, so we place them with canvas.group(). The circle
behind a person has the color of their job in all the diagrams: the chef is the model, the waiter is
the API, and the client is who sends the requests.
"""

# The body ends in the border of the circle, and the head and the hands can go out of it
BODY = "M-150 -150H150V20H98A100 100 0 0 1 -98 20H-150Z"
CIRCLE = "M-100 0A100 100 0 0 1 100 0A100 100 0 0 1 -100 0Z"


def person(c, job, name, x, y, size, clip=BODY):
    c.circle(0, 0, 100, job)
    with c.group(clip=clip):
        c.picture(name, x, y, size)


def chef(c):
    person(c, "chef", "chef", -6, 2, 208)


def waiter(c):
    person(c, "waiter", "waiter", 0, 30, 240)


def client(c):
    person(c, "client", "client", -4, 6, 180)


def other_client(c, number):
    """The face of one of the three clients that share a table, for the small places."""
    x, y = ((194, 30), (-4, -9), (-178, 32))[number]
    person(c, "client", "clients", x, y, 740, CIRCLE)


def question_marks(c):
    """What the waiter has around the head when the order is in Japanese."""
    for x, y, size, turn in ((-50, 14, 40, -20), (-2, -10, 54, -5), (50, 0, 46, 14)):
        with c.group(x, y, turn=turn):
            c.picture("question", 0, 0, size)


def enchiladas(c, steam=False):
    c.ellipse(0, 9, 66, 28, "plate shade")
    c.ellipse(0, 3, 66, 28, "plate")
    c.ellipse(0, 3, 54, 21, "plate shade")
    with c.group(0, 1, turn=-9):
        for x, y in ((3, -11), (0, 1), (-3, 13)):
            c.box(x - 38, y - 7.5, 76, 15, "tortilla", 7.5, "tortilla shade", line=1.6)
            c.ellipse(x + 34, y, 3.6, 5, "tortilla shade")
        c.path(
            "M-22 -19C-10 -24 12 -23 22 -18C27 -10 20 -4 23 3C27 12 18 21 6 20"
            "C-6 24 -22 22 -25 14C-29 6 -20 2 -24 -6C-26 -12 -27 -16 -22 -19Z",
            "sauce",
        )
        c.path("M-17 -13L-8 -2L-2 -14L6 0L13 -12M-18 8L-8 14L0 5L8 15L17 6", None, "plate", 3)
        for x, y in ((-30, -9), (-14, 3), (15, 3), (29, 3), (4, -18), (-30, 14)):
            c.ellipse(x, y, 3.8, 2.5, "leaf")
    if steam:
        for x in (-20, 0, 20):
            c.path(f"M{x} -36q-6 -7 0 -14t0 -14", None, "arrow", 2.6)
