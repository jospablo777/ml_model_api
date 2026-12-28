"""The diagrams for the screen of a computer."""

from canvas import diagram
from parts import JAPANESE_ORDER, code, question, step, ticket
from restaurant import chef, client, enchiladas, other_client, question_marks, waiter


def restaurant_scene(c):
    """The kitchen, the waiter and the client, with their names."""
    people = [
        (130, chef, "The kitchen", "the service"),
        (500, waiter, "The waiter/waitress", "the API"),
        (870, client, "You", "the client"),
    ]
    for x, draw, name, job in people:
        with c.group(x, 190):
            draw(c)
        c.text(x, 326, name, 19, 650)
        c.text(x, 351, job, 16, 450, "soft")


@diagram(
    "restaurant",
    1000,
    366,
    "A restaurant works like an API",
    "A client sits at a table with the menu, raises a hand and says: Red enchiladas, please. The "
    "waiter writes Red enchiladas on a ticket and takes it to the kitchen. The chef cooks them, "
    "and the plate goes back to the waiter, who brings it to the client. The kitchen is the "
    "service, the waiter or waitress is the API, and you are the client.",
)
def restaurant(c):
    restaurant_scene(c)
    c.arrow((774, 122), (598, 122), color="ink", line=3.5)
    c.bubble(716, 46, ["“Red enchiladas, please”"], (840, 106))
    c.arrow((414, 122), (248, 122), color="ink", line=3.5)
    ticket(c, 330, 66, "Red enchiladas")
    for x in (314, 686):
        with c.group(x, 232):
            enchiladas(c, steam=True)
        c.arrow((x - 88, 286), (x + 88, 286), color="teal", line=4)


@diagram(
    "restaurant_japanese",
    1000,
    366,
    "An order that the waiter doesn't understand",
    f"The same client asks for enchiladas in Japanese: {JAPANESE_ORDER} The waiter has three "
    "question marks around the head, and there is no ticket. The way to the kitchen is crossed "
    "out, the chef never receives the order, and no plate comes back.",
)
def restaurant_japanese(c):
    restaurant_scene(c)
    with c.group(488, 80):
        question_marks(c)
    c.arrow((774, 122), (598, 122), color="ink", line=3.5)
    c.bubble(722, 46, [JAPANESE_ORDER], (840, 106), 16, family="japanese")
    c.arrow((414, 122), (248, 122), color="edge", line=3.5)
    c.path("M304 94L358 150M358 94L304 150", None, "red", 8)
    c.arrow((226, 286), (402, 286), color="edge", line=3.5)


@diagram(
    "request_life",
    1000,
    648,
    "The life of a request",
    "The client sends an HTTP POST request with a JSON array to /predict. Inside of our FastAPI "
    "app, the array is read, and Pydantic validates each object. If any input isn't valid, the "
    "client receives a validation error, 422 Unprocessable Content, and the model never works. If "
    "all the inputs are valid, FastAPI creates a list of BikeSharingRequest, our function "
    "transforms the data, the CatBoost model predicts, and the client receives the predictions in "
    "a JSON response.",
)
def request_life(c):
    # What goes out from the client, and what comes back
    c.box(20, 56, 252, 188, "card", stroke="edge")
    c.text(38, 88, "HTTP POST request", 17, 650, align="start")
    request = ["[{", '  "season": "Summer",', '  "mnth": "June",', "  ...", '  "windspeed": 0.2537']
    code(c, 38, 116, [*request, "}]"], 14, 20)
    c.text(38, 366, "You", 19, 650, align="start")
    with c.group(146, 360, 0.66):
        client(c)
    c.box(20, 476, 252, 124, "card", stroke="edge")
    c.text(38, 508, "JSON response", 17, 650, align="start")
    code(c, 38, 536, ["{", '  "predictions": [254.43]', "}"], 14, 20)
    c.arrow((146, 286), (146, 254), color="ink")
    c.arrow((146, 466), (146, 436), color="teal")

    c.box(332, 20, 652, 608, "panel", radius=18)
    c.logo("fastapi", 372, 58, 28, "on panel")
    c.text(396, 65, "FastAPI", 21, 650, "on panel", "start")
    c.text(488, 65, "(app)", 17, 450, "on panel soft", "start", "code")
    c.text(356, 118, "/predict", 15, 500, "on panel amber", "start", "code")

    c.arrow((276, 172), (350, 172), color="on panel arrow")
    step(c, 428, 172, 144, ["Reads the", "JSON array"])
    c.arrow((506, 172), (538, 172), color="on panel arrow")
    step(c, 628, 172, 172, ["Validates each", "object (Pydantic)"])
    c.arrow((720, 172), (752, 172), color="on panel arrow")
    question(c, 850, 172, ["All inputs", "are valid?"], 92)

    c.text(864, 276, "No", 17, 650, "on panel", "start")
    c.arrow((850, 250), (850, 360), (790, 360), color="on panel arrow")
    step(c, 654, 360, 262, ["Validation error", "422 Unprocessable Content"], "on panel red")
    c.arrow((516, 360), (220, 360), color="red", line=3.5)

    c.text(958, 158, "Yes", 17, 650, "on panel")
    c.arrow((950, 172), (964, 172), (964, 530), (946, 530), color="on panel arrow", corner=10)
    c.box(722, 490, 220, 80, "panel node")
    c.text(832, 523, "Creates the objects", 16, 550, "on panel")
    c.text(832, 550, "list[BikeSharingRequest]", 14, 450, "on panel amber", family="code")
    c.arrow((716, 530), (692, 530), color="on panel arrow")
    step(c, 620, 530, 132, ["Transforms", "the data"])
    c.arrow((548, 530), (516, 530), color="on panel arrow")
    with c.group(446, 520, 0.58):
        chef(c)
    c.text(446, 604, "The model predicts", 16, 600, "on panel")
    c.arrow((380, 530), (280, 530), color="teal", line=3.5)


@diagram(
    "event_loop",
    1000,
    574,
    "What the other clients wait, with async def and with def",
    "Two timelines. With async def, the waiter, who is the event loop, goes to the kitchen to cook "
    "a big order, and the cook has nothing to do. Three clients arrive in the meantime, and all of "
    "them wait until the big order is ready. With def, the waiter gives the big order to the cook, "
    "who is a thread, and comes back to the tables. The three clients get their answer when they "
    "arrive, and at the end the waiter brings the big order.",
)
def event_loop(c):
    start, scale = 206, 778

    def at(time):
        return start + time * scale

    def bar(y, begin, end, color, text=None):
        c.box(at(begin), y - 21, (end - begin) * scale, 42, color, 8)
        if text:
            c.text(at((begin + end) / 2), y + 6, text, 16, 600, "on panel")

    def lane(y, draw, name):
        c.arrow((start, y), (984, y), color="edge", line=2, head=False)
        with c.group(48, y, 0.29):
            draw(c)
        c.lines(94, y, name, 15, 1.25, align="start", weight=600)

    def arrival(number, y):
        with c.group(at(arrivals[number]), y, 0.26):
            other_client(c, number)

    arrivals = (0.12, 0.34, 0.56)
    others = {"align": "start", "weight": 600}

    c.text(20, 32, "async def", 19, 600, "red text", "start", "code")
    c.text(138, 32, "The waiter goes to the kitchen to cook", 18, 600, align="start")
    c.lines(94, 106, ["The other", "clients"], 15, 1.25, **others)
    lane(198, waiter, ["The waiter", "(event loop)"])
    lane(266, chef, ["A cook", "(a thread)"])
    bar(198, 0, 0.8, "teal strong", "Cooks the big order")
    c.box(at(0.3), 252, 0.2 * scale, 28, "page", 0)
    c.text(at(0.4), 271, "nothing to do", 15, 450, "soft")
    for number, time in enumerate(arrivals):
        y = 142 - number * 36
        served = 0.835 + number * 0.065
        bar(198, served - 0.025, served + 0.025, "amber strong")
        arrival(number, y)
        c.arrow((at(time) + 34, y), (at(served), y), (at(served), 170), color="red", dash="1 7")

    c.text(20, 344, "def", 19, 600, "teal text", "start", "code")
    c.text(70, 344, "The waiter gives the order to a cook, and comes back", 18, 600, align="start")
    c.lines(94, 394, ["The other", "clients"], 15, 1.25, **others)
    lane(462, waiter, ["The waiter", "(event loop)"])
    lane(530, chef, ["A cook", "(a thread)"])
    bar(462, 0, 0.06, "amber strong")
    bar(530, 0.08, 0.88, "teal strong", "Cooks the big order")
    bar(462, 0.9, 0.96, "amber strong")
    c.arrow((at(0.03), 487), (at(0.03), 530), (at(0.072), 530), color="ink", corner=10)
    c.arrow((at(0.886), 530), (at(0.93), 530), (at(0.93), 490), color="ink", corner=10)
    for number, time in enumerate(arrivals):
        arrival(number, 386)
        c.arrow((at(time), 418), (at(time), 435), color="teal")
        bar(462, time - 0.025, time + 0.025, "amber strong")


@diagram(
    "ci_cd",
    1000,
    420,
    "The way of a change until Docker Hub",
    "A developer pushes a change to GitHub, and that starts GitHub Actions. The first step runs "
    "the checks and the automated tests, the second one builds the Docker image, and the third one "
    "is a smoke test: it starts the container and sends it a request. The three steps run for "
    "amd64 and for arm64. If they pass, the image goes to Docker Hub. If one of them fails, the "
    "process ends and returns an error, and Docker Hub keeps the old image.",
)
def ci_cd(c):
    c.box(20, 150, 112, 112, "panel", radius=18)
    c.logo("github", 76, 206, 66, "on panel")
    c.text(76, 134, "GitHub", 17, 650)
    c.icon("user", 54, 372, 46)
    c.icon("device-laptop", 100, 380, 40)
    c.arrow((76, 336), (76, 276), color="ink")
    c.text(90, 312, "push", 16, 450, "soft", "start")
    c.arrow((140, 206), (190, 206), color="ink")

    c.box(200, 20, 614, 380, "panel", radius=18)
    c.logo("githubactions", 238, 58, 28, "on panel")
    c.text(262, 65, "GitHub Actions", 20, 650, "on panel", "start")
    c.text(642, 64, "in both processors:", 15, 450, "on panel soft", "end")
    for x, processor in ((687, "amd64"), (755, "arm64")):
        c.box(x - 31, 45, 62, 28, "panel node", 14)
        c.text(x, 64, processor, 14, 500, "on panel", family="code")
    steps = [
        ("test-pipe", ["Run automated", "tests"], ["format, types", "and pytest"]),
        ("package", ["Build Docker", "image"], ["with our", "Dockerfile"]),
        ("plug-connected", ["Smoke test"], ["the container", "answers a request"]),
    ]
    for number, (icon, name, what) in enumerate(steps):
        x = 306 + number * 201
        c.box(x - 82, 100, 164, 190, "panel node", 12)
        c.icon(icon, x, 136, 38, "on panel amber")
        c.lines(x, 190, name, 17, 1.25, weight=650, color="on panel")
        c.lines(x, 250, what, 15, 1.3, weight=450, color="on panel soft")
        if number < 2:
            c.arrow((x + 88, 206), (x + 113, 206), color="on panel arrow")
        c.arrow((x, 298), (x, 326), color="on panel arrow", dash="1 7")
    c.box(224, 336, 566, 44, "on panel red")
    c.text(507, 364, "If a step fails, the process ends and returns an error", 16, 600, "on panel")

    c.arrow((822, 206), (866, 206), color="teal", line=3.5)
    c.logo("docker", 930, 200, 80, "teal")
    c.text(930, 134, "Docker Hub", 17, 650)
    c.text(930, 270, "latest", 16, 500, "teal text", family="code")
    c.mark(846, 358, False, 26)
    c.lines(866, 358, ["Docker Hub keeps", "the old image"], 14.5, 1.3, align="start", weight=450)


@diagram(
    "image_layers",
    1000,
    392,
    "The layers of our image",
    "The image has four layers. From the bottom: Python 3.14 slim, with 146 MB, that changes when "
    "Python publishes a new version. The packages of the folder .venv, with 783 MB, that change "
    "when uv.lock changes. The code of the folder app, with 0.04 MB, that changes with each commit "
    "of the app. And the folder predictive_models, with 2 MB, that changes with each version of "
    "the model. The folder .venv comes from a first stage with uv, that isn't part of the image.",
)
def image_layers(c):
    c.text(20, 36, "First stage", 18, 650, align="start")
    c.box(20, 58, 276, 316, None, 14, "edge", "2 8", 3)
    c.text(44, 104, "uv", 19, 600, "ink", "start", "code")
    c.lines(44, 150, ["installs the packages", "of uv.lock"], 16, 1.35, align="start", weight=450)
    c.box(44, 220, 228, 73, "teal strong")
    c.text(158, 263, ".venv", 18, 500, "on panel", family="code")
    c.lines(44, 334, ["The rest stays out", "of our image"], 16, 1.35, align="start", weight=450,
            color="soft")  # fmt: skip
    c.arrow((280, 256), (350, 256), color="teal", line=3.5)

    c.text(362, 36, "Our image", 18, 650, align="start")
    c.text(764, 36, "It changes when...", 16, 450, "soft", "start")
    layers = [
        ("predictive_models", "2 MB", 2, ["we publish a version", "of the model"]),
        ("app", "0.04 MB", 0.04, ["we change the code"]),
        (".venv", "783 MB", 783, ["uv.lock changes"]),
        ("python:3.14-slim", "146 MB", 146, ["Python publishes", "a new version"]),
    ]
    for number, (name, size, megabytes, when) in enumerate(layers):
        y = 58 + number * 81
        c.box(362, y, 380, 73, "node")
        # The line below each name has the size of the layer
        c.box(382, y + 50, 340, 8, "page", 4)
        c.box(382, y + 50, max(340 * megabytes / 783, 8), 8, "teal", 4)
        c.text(382, y + 33, name, 17, 500, "ink", "start", "code")
        c.text(722, y + 33, size, 17, 600, "ink", "end")
        c.lines(764, y + 36, when, 16, 1.3, align="start", weight=450)


@diagram(
    "test_groups",
    1000,
    402,
    "What each group of tests looks at",
    "The parts of the project are the contract, the transformation of the data, the model, the "
    "explanation, the training, and the monitoring. The unit tests look at the contract and the "
    "transformation. The inference tests look at the model. The tests of the API cross the "
    "contract, the transformation, the model and the explanation, like a real request. The tests "
    "of the explanations look at the model and the explanation, the ones of the training look at "
    "the training, and the ones of the monitoring look at the monitoring.",
)
def test_groups(c):
    left, wide = 262, 122
    parts = ["Contract", "Transform", "Model", "Explanation", "Training", "Monitoring"]
    for number, part in enumerate(parts):
        x = left + number * wide
        c.box(x + 4, 16, wide - 8, 44, "panel", 8)
        c.text(x + wide / 2, 44, part, 16, 600, "on panel")
        c.arrow((x + wide / 2, 68), (x + wide / 2, 390), color="edge", line=1.5, head=False)
    groups = [
        ("test_unit.py", 0, 2, "each part, alone"),
        ("test_inference.py", 2, 3, "the model"),
        ("test_api.py", 0, 4, "the whole way, like a client"),
        ("test_explanations.py", 2, 4, "do they add up?"),
        ("test_training.py", 4, 5, "the exam"),
        ("test_monitoring.py", 5, 6, "the alarm"),
    ]
    for number, (name, begin, end, what) in enumerate(groups):
        y = 96 + number * 54
        c.text(20, y + 6, name, 16, 500, "ink", "start", "code")
        color = "amber strong" if name == "test_api.py" else "teal strong"
        c.box(left + begin * wide + 4, y - 19, (end - begin) * wide - 8, 38, color, 8)
        c.text(left + (begin + end) * wide / 2, y + 6, what, 15.5, 600, "on panel")


@diagram(
    "model_life",
    1000,
    470,
    "The life of a model",
    "A circle with eight stations. The data passes its checks, the training follows a recipe, the "
    "exam compares the model with a table, and the version stores the model, its metadata and its "
    "card. The promotion decides if the version goes to production, where the API answers. The "
    "monitoring compares the predictions with the reality, and when the alarm rings we go back to "
    "the data. From production there is a way back to the previous version, with the variable "
    "MODEL_VERSION=1.0.0.",
)
def model_life(c):
    top = [
        ("database", "Data", "with its checks"),
        ("school", "Training", "a recipe in a script"),
        ("trophy", "Exam", "against a table"),
        ("file-certificate", "Version", "with its grades"),
    ]
    bottom = [
        ("bell-ringing", "Alarm", "2 strange months"),
        ("chart-dots-3", "Monitoring", "against the reality"),
        ("server", "Production", "the API answers"),
        ("certificate", "Promotion", "only if it's better"),
    ]
    columns = [20, 271, 522, 773]
    for y, stations in ((20, top), (330, bottom)):
        for x, (icon, name, what) in zip(columns, stations, strict=True):
            production = name == "Production"
            c.box(x, y, 207, 116, "teal strong" if production else "card",
                  stroke=None if production else "edge")  # fmt: skip
            c.icon(icon, x + 36, y + 40, 34, "on panel" if production else "teal")
            c.text(x + 64, y + 47, name, 19, 650, "on panel" if production else "ink", "start")
            c.text(x + 20, y + 90, what, 16, 450, "on panel" if production else "soft", "start")
    for x in columns[:3]:
        c.arrow((x + 214, 78), (x + 243, 78), color="ink")
        c.arrow((x + 243, 388), (x + 214, 388), color="ink")
    c.arrow((876, 146), (876, 318), color="ink")
    c.arrow((123, 318), (123, 146), color="ink")
    c.text(142, 238, "We train again", 16, 550, "ink", "start")
    c.arrow((625, 320), (625, 232), (820, 232), (820, 148), color="amber", line=3.5, dash="1 8")
    c.icon("arrow-back-up", 482, 214, 26, "amber text", line=2)
    c.text(606, 220, "The way back", 16, 600, "amber text", "end")
    c.text(606, 246, "MODEL_VERSION=1.0.0", 14.5, 500, "ink", "end", "code")
