"""
The same diagrams for the screen of a phone.

They are narrow and tall. With the wide versions, the reader would have to zoom or move the diagram
to a side to read it.
"""

from canvas import DIAGRAMS, diagram, width_of
from parts import JAPANESE_ORDER, code, question, step, ticket
from restaurant import chef, client, enchiladas, other_client, question_marks, waiter

WIDTH = 400


def phone(name, height):
    """The narrow version of a diagram, with the title and the description of the wide one."""
    wide = next(diagram for diagram in DIAGRAMS if diagram.name == name)
    return diagram(f"{name}-phone", WIDTH, height, wide.title, wide.description)


def restaurant_column(c):
    """The kitchen, the waiter and the client, one below the other, with their names."""
    people = [
        (66, chef, ["The kitchen"], "the service"),
        (262, waiter, ["The waiter/", "waitress"], "the API"),
        (458, client, ["You"], "the client"),
    ]
    for y, draw, name, job in people:
        with c.group(200, y, 0.6):
            draw(c)
        first = y - 4 - 10 * (len(name) - 1)
        for number, line in enumerate(name):
            c.text(278, first + number * 21, line, 17, 650, align="start")
        c.text(278, first + len(name) * 21, job, 15, 450, "soft", "start")


@phone("restaurant", 526)
def restaurant(c):
    restaurant_column(c)
    c.arrow((180, 392), (180, 332), color="ink", line=3.5)
    c.bubble(82, 354, ["“Red enchiladas,", "please”"], (150, 412), 14.5)
    c.arrow((180, 196), (180, 136), color="ink", line=3.5)
    with c.group(84, 164, 0.86):
        ticket(c, 0, 0, "Red enchiladas")
    for y in (134, 330):
        c.arrow((220, y), (220, y + 62), color="teal", line=4)
        with c.group(300, y + 42, 0.66):
            enchiladas(c, steam=True)


@phone("restaurant_japanese", 526)
def restaurant_japanese(c):
    restaurant_column(c)
    with c.group(80, 238, 0.8):
        question_marks(c)
    half = len(JAPANESE_ORDER) // 2
    order = [JAPANESE_ORDER[:half], JAPANESE_ORDER[half:]]
    c.arrow((180, 392), (180, 332), color="ink", line=3.5)
    c.bubble(82, 354, order, (150, 412), 14.5, family="japanese")
    c.arrow((180, 196), (180, 136), color="edge", line=3.5)
    c.path("M160 146L200 186M200 146L160 186", None, "red", 7)
    c.arrow((224, 134), (224, 196), color="edge", line=3.5)


@phone("request_life", 992)
def request_life(c):
    with c.group(54, 80, 0.42):
        client(c)
    c.text(54, 146, "You", 17, 650)
    c.box(112, 10, 276, 160, "card", stroke="edge")
    c.text(128, 40, "HTTP POST request", 17, 650, align="start")
    request = ["[{", '  "season": "Summer",', '  "mnth": "June",', "  ...", '  "windspeed": 0.2537']
    code(c, 128, 66, [*request, "}]"], 14, 18)
    c.arrow((250, 178), (250, 206), color="ink")

    c.box(12, 214, 376, 640, "panel", radius=18)
    c.logo("fastapi", 42, 246, 26, "on panel")
    c.text(63, 253, "FastAPI", 20, 650, "on panel", "start")
    c.text(150, 253, "(app)", 15, 450, "on panel soft", "start", "code")
    c.text(372, 253, "/predict", 15, 500, "on panel amber", "end", "code")

    step(c, 250, 300, 236, ["Reads the JSON array"], height=48)
    c.arrow((250, 330), (250, 346), color="on panel arrow")
    step(c, 250, 388, 236, ["Validates each", "object (Pydantic)"], height=68)
    c.arrow((250, 428), (250, 442), color="on panel arrow")
    question(c, 250, 502, ["All inputs", "are valid?"], 96, 54)

    c.text(142, 488, "No", 16, 650, "on panel")
    c.arrow((148, 502), (132, 502), color="on panel arrow")
    step(c, 74, 502, 102, ["Validation", "error 422"], "on panel red", 64)
    c.arrow((54, 542), (54, 872), color="red", line=3.5)

    c.text(264, 580, "Yes", 16, 650, "on panel", "start")
    c.arrow((250, 562), (250, 588), color="on panel arrow")
    c.box(132, 594, 236, 70, "panel node")
    c.text(250, 623, "Creates the objects", 16, 550, "on panel")
    c.text(250, 648, "list[BikeSharingRequest]", 14, 450, "on panel amber", family="code")
    c.arrow((250, 670), (250, 686), color="on panel arrow")
    step(c, 250, 716, 236, ["Transforms the data"], height=48)
    c.arrow((250, 746), (250, 760), color="on panel arrow")
    with c.group(250, 804, 0.4):
        chef(c)
    c.lines(299, 804, ["The model", "predicts"], 15, 1.3, align="start", weight=600,
            color="on panel")  # fmt: skip
    c.arrow((250, 850), (250, 878), color="teal", line=3.5)

    c.box(112, 888, 276, 96, "card", stroke="edge")
    c.text(128, 917, "JSON response", 17, 650, align="start")
    code(c, 128, 939, ["{", '  "predictions": [254.43]', "}"], 14, 17)
    with c.group(54, 924, 0.42):
        client(c)


@phone("event_loop", 706)
def event_loop(c):
    start, scale = 16, 368

    def at(time):
        return start + time * scale

    def bar(y, begin, end, color, text=None):
        c.box(at(begin), y - 18, (end - begin) * scale, 36, color, 7)
        if text:
            c.text(at((begin + end) / 2), y + 5, text, 15.5, 600, "on panel")

    def lane(y, draw, name):
        """The line of one worker, with their portrait below it."""
        c.arrow((start, y), (start + scale, y), color="edge", line=2, head=False)
        with c.group(78, y + 44, 0.2):
            draw(c)
        c.text(106, y + 49, name, 15, 600, align="start")

    def arrival(number, y):
        with c.group(at(arrivals[number]), y, 0.17):
            other_client(c, number)

    arrivals = (0.12, 0.34, 0.56)

    c.text(16, 26, "async def", 17, 600, "red text", "start", "code")
    c.text(118, 26, "The waiter goes to the kitchen to cook", 14.5, 600, align="start")
    c.text(16, 60, "The other clients", 15, 600, align="start")
    lane(196, waiter, "The waiter (event loop)")
    lane(294, chef, "A cook (a thread)")
    bar(196, 0, 0.8, "teal strong", "Cooks the big order")
    c.box(at(0.4) - 56, 282, 112, 24, "page", 0)
    c.text(at(0.4), 299, "nothing to do", 14.5, 450, "soft")
    for number, time in enumerate(arrivals):
        y = 144 - number * 33
        served = 0.84 + number * 0.066
        bar(196, served - 0.026, served + 0.026, "amber strong")
        arrival(number, y)
        c.arrow((at(time) + 25, y), (at(served), y), (at(served), 172), color="red", dash="1 7")

    c.text(16, 396, "def", 17, 600, "teal text", "start", "code")
    c.lines(58, 402, ["The waiter gives the order to a cook,", "and comes back"], 14.5, 1.35,
            align="start", weight=600)  # fmt: skip
    c.text(16, 446, "The other clients", 15, 600, align="start")
    lane(538, waiter, "The waiter (event loop)")
    lane(636, chef, "A cook (a thread)")
    bar(538, 0, 0.06, "amber strong")
    bar(636, 0.09, 0.87, "teal strong", "Cooks the big order")
    bar(538, 0.9, 0.96, "amber strong")
    c.arrow((at(0.03), 562), (at(0.03), 636), (at(0.075), 636), color="ink", corner=10)
    c.arrow((at(0.885), 636), (at(0.93), 636), (at(0.93), 566), color="ink", corner=10)
    for number, time in enumerate(arrivals):
        arrival(number, 474)
        c.arrow((at(time), 497), (at(time), 512), color="teal")
        bar(538, time - 0.026, time + 0.026, "amber strong")


@phone("ci_cd", 640)
def ci_cd(c):
    c.icon("user", 46, 58, 44)
    c.icon("device-laptop", 90, 66, 38)
    c.text(150, 46, "push", 16, 450, "soft")
    c.arrow((122, 58), (178, 58), color="ink")
    c.box(190, 14, 88, 88, "panel", radius=16)
    c.logo("github", 234, 58, 52, "on panel")
    c.text(290, 64, "GitHub", 17, 650, align="start")
    c.arrow((234, 110), (234, 134), color="ink")

    c.box(12, 142, 376, 362, "panel", radius=18)
    c.logo("githubactions", 42, 173, 26, "on panel")
    c.text(64, 180, "GitHub Actions", 19, 650, "on panel", "start")
    c.text(28, 212, "in both processors:", 15, 450, "on panel soft", "start")
    for x, processor in ((208, "amd64"), (275, "arm64")):
        c.box(x - 30, 194, 60, 27, "panel node", 13)
        c.text(x, 212, processor, 14, 500, "on panel", family="code")
    steps = [
        ("test-pipe", "Run automated tests", "format, types and pytest"),
        ("package", "Build Docker image", "with our Dockerfile"),
        ("plug-connected", "Smoke test", "it answers a request"),
    ]
    for number, (icon, name, what) in enumerate(steps):
        y = 266 + number * 92
        c.box(24, y - 34, 236, 68, "panel node", 12)
        c.icon(icon, 50, y, 32, "on panel amber")
        c.text(76, y - 4, name, 16, 650, "on panel", "start")
        c.text(76, y + 17, what, 14.5, 450, "on panel soft", "start")
        if number < 2:
            c.arrow((142, y + 39), (142, y + 53), color="on panel arrow")
        c.arrow((266, y), (285, y), color="on panel arrow", dash="1 7")
    c.box(294, 232, 82, 252, "on panel red")
    fails = ["If a step", "fails, the", "process", "ends and", "returns", "an error"]
    c.lines(335, 358, fails, 15, 1.45, weight=600, color="on panel")

    c.arrow((142, 490), (142, 542), color="teal", line=3.5)
    c.logo("docker", 142, 586, 64, "teal")
    c.lines(94, 580, ["Docker", "Hub"], 17, 1.25, align="end", weight=650)
    c.text(190, 594, "latest", 16, 500, "teal text", "start", "code")
    c.mark(330, 532, False, 26)
    c.lines(330, 572, ["Docker Hub", "keeps the", "old image"], 14.5, 1.3, weight=450)


@phone("image_layers", 604)
def image_layers(c):
    c.text(16, 30, "Our image", 18, 650, align="start")
    c.text(352, 30, "It changes when...", 15, 450, "soft", "end")
    layers = [
        ("predictive_models", "2 MB", 2, "we publish a version of the model"),
        ("app", "0.04 MB", 0.04, "we change the code"),
        (".venv", "783 MB", 783, "uv.lock changes"),
        ("python:3.14-slim", "146 MB", 146, "Python publishes a new version"),
    ]
    for number, (name, size, megabytes, when) in enumerate(layers):
        y = 46 + number * 96
        c.box(16, y, 336, 88, "node")
        c.text(32, y + 28, name, 16.5, 500, "ink", "start", "code")
        c.text(336, y + 28, size, 16.5, 600, "ink", "end")
        # The line below each name has the size of the layer
        c.box(32, y + 41, 304, 8, "page", 4)
        c.box(32, y + 41, max(304 * megabytes / 783, 8), 8, "teal", 4)
        c.text(32, y + 73, when, 15, 450, align="start")

    c.box(16, 450, 336, 142, None, 14, "edge", "2 8", 3)
    c.text(32, 482, "First stage", 18, 650, align="start")
    c.text(32, 508, "uv", 15.5, 600, "ink", "start", "code")
    c.text(58, 508, "installs the packages of uv.lock", 15, 450, align="start")
    c.lines(32, 552, ["The rest stays", "out of our image"], 15, 1.35, align="start", weight=450,
            color="soft")  # fmt: skip
    c.box(196, 526, 140, 52, "teal strong")
    c.text(266, 558, ".venv", 17, 500, "on panel", family="code")
    c.arrow((342, 552), (378, 552), (378, 282), (360, 282), color="teal", line=3.5)


@phone("test_groups", 440)
def test_groups(c):
    left, wide = 16, 61.3
    parts = ["Contract", "Transform", "Model", "Explanation", "Training", "Monitoring"]
    for number, part in enumerate(parts):
        # The names don't fit in one row, so every second name goes in a row below
        x, y = left + (number + 0.5) * wide, 8 + number % 2 * 36
        c.arrow((x, y + 30), (x, 430), color="edge", line=1.5, head=False)
        space = width_of(part, 14, 600) + 16
        c.box(x - space / 2, y, space, 30, "panel", 7)
        c.text(x, y + 20, part, 14, 600, "on panel")
    groups = [
        ("test_unit.py", 0, 2, "each part, alone"),
        ("test_inference.py", 2, 3, "the model"),
        ("test_api.py", 0, 4, "the whole way, like a client"),
        ("test_explanations.py", 2, 4, "do they add up?"),
        ("test_training.py", 4, 5, "the exam"),
        ("test_monitoring.py", 5, 6, "the alarm"),
    ]
    for number, (name, begin, end, what) in enumerate(groups):
        y = 106 + number * 57
        space = width_of(name, 14.5, 500, "code")
        # A box with the color of the page, so the vertical lines don't cross the letters
        c.box(left - 4, y - 14, space + width_of(what, 14.5, 450) + 18, 20, "page", 0)
        c.text(left, y, name, 14.5, 500, "ink", "start", "code")
        c.text(left + space + 10, y, what, 14.5, 450, "soft", "start")
        color = "amber strong" if name == "test_api.py" else "teal strong"
        c.box(left + begin * wide + 3, y + 11, (end - begin) * wide - 6, 20, color, 6)


@phone("model_life", 504)
def model_life(c):
    left = [
        ("database", "Data", "with its checks"),
        ("school", "Training", "a recipe in a script"),
        ("trophy", "Exam", "against a table"),
        ("file-certificate", "Version", "with its grades"),
    ]
    right = [
        ("bell-ringing", "Alarm", "2 strange months"),
        ("chart-dots-3", "Monitoring", "against the reality"),
        ("server", "Production", "the API answers"),
        ("certificate", "Promotion", "only if it's better"),
    ]
    for x, stations in ((12, left), (218, right)):
        for number, (icon, name, what) in enumerate(stations):
            y = 44 + number * 106
            production = name == "Production"
            c.box(x, y, 170, 76, "teal strong" if production else "card",
                  stroke=None if production else "edge")  # fmt: skip
            c.icon(icon, x + 26, y + 28, 27, "on panel" if production else "teal")
            c.text(x + 46, y + 34, name, 17, 650, "on panel" if production else "ink", "start")
            c.text(x + 14, y + 61, what, 15, 450, "on panel" if production else "soft", "start")
    for y in (127, 233, 339):
        c.arrow((97, y), (97, y + 17), color="ink")
        c.arrow((303, y + 17), (303, y), color="ink")
    c.arrow((303, 38), (303, 18), (97, 18), (97, 36), color="ink")
    c.box(140, 6, 120, 24, "page", 0)
    c.text(200, 23, "We train again", 15.5, 550)
    c.arrow((188, 422), (211, 422), color="ink")
    c.arrow((212, 294), (200, 294), (200, 386), (189, 386), color="amber", dash="1 8", corner=8)
    c.icon("arrow-back-up", 42, 481, 24, "amber text", line=2)
    c.text(60, 487, "The way back:", 15.5, 600, "amber text", "start")
    c.text(180, 487, "MODEL_VERSION=1.0.0", 14.5, 500, "ink", "start", "code")
