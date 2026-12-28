"""
The people and the food of our restaurant.

Each function draws around the point 0, 0 of the canvas, so we place them with canvas.group(). The
people are portraits in a circle of 200 units, with the color of their job in all the diagrams: the
chef is the model, the waiter is the API, and the client is who sends the requests. The client came
by bike.
"""

# The body ends a bit before the border of the portrait
CIRCLE = "M-130 -150H130V0H92A92 92 0 0 1 -92 0H-130Z"


def eyes(c, y):
    for x in (-9, 9):
        c.circle(x, y, 2.9, "hair")


def sleeve(c, path, width=20):
    # The wider line below is the border between a white sleeve and a white coat
    c.path(path, None, "cloth shade", width + 5)
    c.path(path, None, "cloth", width)


def chef(c):
    c.circle(0, 0, 100, "teal soft")
    with c.group(clip=CIRCLE):
        c.path("M-70 104C-72 58 -56 34 -24 21H24C56 34 72 58 70 104Z", "cloth")
        c.box(-11, 0, 22, 28, "skin 1", 6)
        c.path("M-22 16L0 28L22 16L16 39L0 47L-16 39Z", "teal")
        for x in (-13, 13):
            c.circle(x, 60, 3.2, "dark cloth")
        # The bowl, and the arms that hold it
        sleeve(c, "M-58 56C-68 80 -62 92 -46 88")
        c.path("M30 50L10 78", None, "wood", 5.5)
        c.ellipse(0, 76, 36, 7, "sauce")
        c.path("M-37 76H37C37 100 22 112 0 112C-22 112 -37 100 -37 76Z", "clay")
        c.box(-42, 72, 84, 8, "clay dark", 4)
        c.circle(-41, 83, 9, "skin 1")
        sleeve(c, "M58 56C72 76 60 74 42 57")
        c.circle(33, 50, 9, "skin 1")
    c.circle(0, 0, 98, None, "teal", 4)
    c.circle(-27, -12, 5.5, "skin 1")
    c.circle(27, -12, 5.5, "skin 1")
    c.circle(0, -14, 27, "skin 1")
    # The hat
    for x, y, radius in ((-20, -58, 17), (20, -58, 17), (0, -64, 22)):
        c.circle(x, y, radius, "cloth")
    c.path("M-26 -58H26V-31Q0 -40 -26 -31Z", "cloth")
    c.path("M-26 -31Q0 -40 26 -31", None, "cloth shade", 3)
    c.path("M-9 -68V-53M9 -68V-53", None, "cloth shade", 2.5)
    eyes(c, -16)
    c.path("M0 -2C-5 -8 -16 -6 -20 3C-13 1 -6 5 0 2C6 5 13 1 20 3C16 -6 5 -8 0 -2Z", "hair")


def waiter(c, confused=False):
    c.circle(0, 0, 100, "amber soft")
    with c.group(clip=CIRCLE):
        c.box(-10, -4, 20, 30, "skin 2", 6)
        sleeve(c, "M-36 42C-58 50 -62 76 -46 92")
        sleeve(c, "M34 42C58 54 70 44 73 16")
        c.path("M-41 104C-45 62 -46 36 -20 21H20C46 36 45 62 41 104Z", "amber")
        c.path("M-17 17L0 56L17 17Z", "cloth")
        for y in (67, 83):
            c.circle(0, y, 3, "amber soft")
    c.circle(0, 0, 98, None, "amber", 4)
    c.circle(73, 7, 9.5, "skin 2")
    c.path("M0 25L-13 17V33ZM0 25L13 17V33Z", "hair", "hair", 2)
    # The tray
    c.path("M47 -8A27 26 0 0 1 101 -8Z", "metal light")
    c.path("M57 -14A18 17 0 0 1 68 -27", None, "cloth", 3)
    c.circle(74, -37, 4.2, "metal")
    c.box(38, -8, 72, 6, "metal", 3)
    c.circle(-26, -18, 5, "skin 2")
    c.circle(26, -18, 5, "skin 2")
    c.circle(0, -20, 26, "skin 2")
    c.path(
        "M-27 -20C-30 -46 -14 -52 4 -51C22 -50 30 -38 27 -19C22 -28 16 -35 8 -37"
        "C-4 -32 -22 -36 -27 -20Z",
        "hair",
    )
    eyes(c, -18)
    if confused:
        c.path("M-15 -26L-6 -28M5 -31Q10 -34 15 -29", None, "hair", 2.6)
        c.path("M-8 -5q4 -5 8 -1t8 -1", None, "hair", 2.6)
        for x, y, size, turn in ((-46, -44, 34, -16), (-5, -58, 42, -4), (37, -48, 36, 14)):
            with c.group(x, y, turn=turn):
                c.text(0, 0, "?", size, 800, "amber")
    else:
        c.path("M-8 -7Q0 1 8 -7", None, "hair", 2.6)


def client(c):
    c.circle(0, 0, 100, "node")
    c.path("M-28 -30C-36 -6 -34 16 -26 24H26C34 16 36 -6 28 -30Z", "hair")
    with c.group(clip=CIRCLE):
        c.box(-10, -2, 20, 34, "skin 3", 6)
        c.path("M-62 104C-64 62 -48 38 -20 28Q0 40 20 28C48 38 64 62 62 104Z", "dark cloth")
        # A hungry client is ready before the food arrives
        c.path("M-46 78V28M-54 14V22Q-54 32 -46 32Q-38 32 -38 22V14M-46 14V30", None, "metal", 3.4)
        c.path("M46 78V34", None, "metal", 4)
        c.path("M45 42V8Q57 16 54 42Z", "metal", "metal", 2)
        c.circle(-46, 58, 9.5, "skin 3")
        c.circle(46, 58, 9.5, "skin 3")
        c.box(-104, 68, 208, 12, "wood", 0)
        c.box(-104, 80, 208, 30, "wood dark", 0)
    c.circle(0, 0, 98, None, "soft", 4)
    c.circle(0, -14, 25, "skin 3")
    # The helmet
    c.path("M-35 -23C-39 -56 -18 -68 0 -68C18 -68 39 -56 35 -23Q0 -36 -35 -23Z", "red")
    c.path("M0 -60V-44M-15 -57Q-20 -48 -20 -39M15 -57Q20 -48 20 -39", None, "node", 4.5)
    eyes(c, -12)
    c.path("M-8 -2Q0 7 8 -2", None, "hair", 2.6)


def rider(c):
    """Only the head of the client, for the places where the portrait doesn't fit."""
    c.path("M-28 -16C-36 8 -34 30 -26 38H26C34 30 36 8 28 -16Z", "hair")
    c.circle(0, 0, 25, "skin 3")
    c.path("M-35 -9C-39 -42 -18 -54 0 -54C18 -54 39 -42 35 -9Q0 -22 -35 -9Z", "red")
    eyes(c, 2)
    c.path("M-8 12Q0 21 8 12", None, "hair", 2.6)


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
