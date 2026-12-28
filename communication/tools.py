"""
The two interactive tools of the article: their data, and the proof that they answer like our API.

GitHub Pages only keeps files, so the tools can't ask a server. The first one has answers that the
API gave during the render. The second one has the trees of the model, and interactive/model.js
repeats the work of the API with them. Each render asks the same questions to the tools and to the
API, and it stops if one answer is different.
"""

import json
import random
import subprocess
import tempfile
from collections.abc import Iterable, Sequence
from datetime import datetime
from itertools import product
from pathlib import Path
from typing import Any

import polars as pl
from article import HOUR, REQUEST, client

from app.services.ml_model import load_version, read_production
from app.services.requests_to_polars import WEATHER_CODES

INTERACTIVE = Path(__file__).parent / "interactive"
NOT_SENT = object()

# What the reader can choose for each field. The first value is the one of our request, and the last
# one is always a mistake
CHOICES: dict[str, list[Any]] = {
    "season": ["Summer", "Winter", "summer", "Robert'); DROP TABLE Students;--"],
    "mnth": ["June", "December", "Juni"],
    "hr": [14, "14", "2 pm", -1],
    "holiday": ["No", "Yes", "no"],
    "weekday": ["Monday", "Sunday", "Mon"],
    "workingday": ["Yes", "No", True],
    "weathersit": [1, 3, "rain"],
    "temp": [0.78, 28.7],
    "atemp": [0.697, NOT_SENT],
    "hum": [0.43, 43],
    "windspeed": [0.2537, "strong"],
}
EXAMPLES: dict[str, dict[str, Any]] = {
    "Our request": {},
    "A Sunday at work": {"weekday": "Sunday"},
    "Little Bobby Tables": {"season": "Robert'); DROP TABLE Students;--"},
    "Everything wrong": {name: values[-1] for name, values in CHOICES.items()},
}

# The first hour that the reader sees, and some days that surprise the model
DAYS = [
    (
        "Our Monday",
        datetime(2012, 6, 25, 14),
        "The hour of our request.",
    ),
    (
        "An earthquake",
        datetime(2011, 8, 23, 14),
        "At 13:51, an earthquake of magnitude 5.8 shook Washington, and many people went home "
        "early. The model only sees a sunny Tuesday.",
    ),
    (
        "A hurricane",
        datetime(2012, 10, 30, 19),
        "Sandy closed the service for 36 hours, and it came back at 13:00. The model only sees a "
        "cloudy Tuesday.",
    ),
    (
        "The day after Thanksgiving",
        datetime(2012, 11, 23, 8),
        "For the calendar it's a working Friday. At 8:00, the city is still thinking about the "
        "turkey.",
    ),
    (
        "The holiday of one city",
        datetime(2012, 4, 16, 8),
        "Emancipation Day is a holiday in Washington, D.C., and the federal offices open. The "
        "model expects a quiet holiday, and the city goes to work.",
    ),
]


def show(tool: str, data: dict[str, Any]) -> None:
    """Write the place of a tool in the page. interactive/start.js draws it there."""
    content = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", r"<\/")
    print(f'```{{=html}}\n<div class="tool" data-tool="{tool}">')
    print(f'<script type="application/json">{content}</script>')
    print("<noscript>This tool needs JavaScript.</noscript>\n</div>\n```")


def ask_tool(tool: str, data: Any, questions: Iterable[Any]) -> list[Any]:
    """Run the code of a tool without a browser, with the engine of JavaScript of Quarto."""
    with tempfile.TemporaryDirectory() as folder:
        file = Path(folder) / "questions.json"
        file.write_text(json.dumps({"tool": tool, "data": data, "questions": list(questions)}))
        command = ["quarto", "run", str(INTERACTIVE / "answer.js"), str(file)]
        return json.loads(subprocess.run(command, capture_output=True, check=True).stdout)


def break_request() -> None:
    """The request of the article, with a list of values for each field."""

    def ask(chosen: Sequence[int]) -> dict[str, Any]:
        body = {name: CHOICES[name][i] for name, i in zip(CHOICES, chosen, strict=True)}
        sent = {name: value for name, value in body.items() if value is not NOT_SENT}
        answer = client.post("/predict", json=[sent])
        return {
            "status": f"{answer.status_code} {answer.reason_phrase}",
            "type": answer.headers["content-type"],
            "body": answer.json(),
        }

    assert {name: values[0] for name, values in CHOICES.items()} == REQUEST
    ours = [0] * len(CHOICES)
    fields = []
    for position, (name, values) in enumerate(CHOICES.items()):
        options = []
        for i, value in enumerate(values):
            answer = ask([*ours[:position], i, *ours[position + 1 :]])
            errors = answer["body"].get("errors", [])
            text = "(missing)" if value is NOT_SENT else json.dumps(value)
            # The rules for several fields point to the whole request, and they aren't an error of
            # this value
            own = [error for error in errors if error["pointer"] != "#/0"]
            options.append({"text": text, "errors": own})
        assert options[-1]["errors"], f"The last value of {name} has to be a mistake"
        fields.append({"name": name, "options": options})

    problems = []
    for mistakes in range(1, len(CHOICES) + 1):
        first = [len(values) - 1 for values in list(CHOICES.values())[:mistakes]]
        problem = ask(first + ours[mistakes:])
        assert len(problem["body"].pop("errors")) == mistakes
        problems.append(problem)

    right = [[i for i, option in enumerate(f["options"]) if not option["errors"]] for f in fields]
    data = {
        "fields": fields,
        "problems": problems,
        "answers": {"".join(map(str, chosen)): ask(chosen) for chosen in product(*right)},
        "examples": [
            {
                "name": name,
                "chosen": [
                    values.index(change.get(field, values[0])) for field, values in CHOICES.items()
                ],
            }
            for name, change in EXAMPLES.items()
        ],
    }

    luck = random.Random(0)
    questions = [[luck.randrange(len(v)) for v in CHOICES.values()] for _ in range(300)]
    questions += [example["chosen"] for example in data["examples"]]
    for question, answer in zip(questions, ask_tool("break_request", data, questions), strict=True):
        assert answer == ask(question), f"The tool has another answer for {question}"
    show("break_request", data)


def ask_model() -> None:
    """The trees of the model and its hours, in a file that the browser asks for."""
    ml_model = load_version(read_production().version)
    features = ml_model.metadata.features
    with tempfile.TemporaryDirectory() as folder:
        file = Path(folder) / "model.json"
        ml_model.regressor.save_model(str(file), format="json")
        trees = json.loads(file.read_text())["oblivious_trees"]
    splits = [(s["float_feature_index"], s["border"]) for tree in trees for s in tree["splits"]]
    questions = sorted(set(splits))

    # A row for each hour, also for the ones that the data doesn't have
    first, last = ml_model.metadata.first_hour, ml_model.metadata.last_hour
    clock = pl.select(starts_at=pl.datetime_range(first, last, "1h"))
    hours = clock.join(ml_model.hours, on="starts_at", how="left")
    sky, month = pl.col("weather_code"), pl.col("starts_at").dt.strftime("%Y-%m")
    usual = ml_model.hours.group_by(month=month, sky=sky).agg(
        pl.col("humidity_percent", "wind_kmh").median().round().cast(pl.Int32)
    )
    names = {code: name for name, code in WEATHER_CODES.items()}
    holidays = ml_model.hours.filter(is_holiday=1)["starts_at"].dt.date().unique().sort()
    data = {
        "questions": [(features[feature], border) for feature, border in questions],
        "trees": [questions.index(split) for split in splits],
        "leaves": [round(leaf, 8) for tree in trees for leaf in tree["leaf_values"]],
        "errors": [ml_model.metadata.interval.low, ml_model.metadata.interval.high],
        "holidays": holidays.cast(pl.String).to_list(),
        "usual": {
            month: {
                names[row["sky"]]: {key: row[key] for key in ("humidity_percent", "wind_kmh")}
                for row in rows.iter_rows(named=True)
            }
            for (month,), rows in usual.sort("month", "sky").group_by("month", maintain_order=True)
        },
        # With fewer decimals the file is smaller, and no hour changes its prediction
        "hours": hours.select(
            sky=sky.fill_null(0),
            temperature=pl.col("temperature_c").round(1),
            humidity=pl.col("humidity_percent").round().cast(pl.Int32),
            wind=pl.col("wind_kmh").round().cast(pl.Int32),
            rentals="rentals",
        ).to_dict(as_series=False),
    }
    (INTERACTIVE / "ask_model.json").write_text(json.dumps(data, separators=(",", ":")))

    def state(starts_at: datetime, sky: str = "real", degrees: int = 0) -> dict[str, Any]:
        row = int((starts_at - first).total_seconds() // 3600)
        return {"row": row, "sky": sky, "degrees": degrees}

    luck = random.Random(0)
    known = ml_model.hours["starts_at"].to_list()
    days = [{"name": name, "note": note, "state": state(hour)} for name, hour, note in DAYS]
    states = [day["state"] for day in days]
    states += [
        state(luck.choice(known), luck.choice(["real", *WEATHER_CODES]), luck.randint(-10, 10))
        for _ in range(40)
    ]
    looks = ask_tool("ask_model", data, states)
    for look in looks:
        check_look(look)

    # Another sky brings its usual humidity and wind, and they are the ones of the API
    rain = ask_tool("ask_model", data, [days[0]["state"] | {"sky": "rain"}])[0]
    what_if = client.post("/v2/explain", json=HOUR).json()["what_if"]
    expected = next(part["value"] for part in what_if if part["change"] == "rain")
    assert expected in [part["value"] for part in rain["explanation"]["contributions"]]

    show("ask_model", {"days": days, "first": looks[0]})


def check_look(look: dict[str, Any]) -> None:
    """Send the request of the tool to the API, and compare all that they say."""

    def same(ours: float, api: float) -> bool:
        return abs(ours - api) < 0.051  # The API answers with one decimal

    explained = client.post("/v2/explain", json=look["request"]).json()
    now = next(hour for hour in look["hours"] if hour["request"] == look["request"])
    predicted = client.post("/v2/predict", json=[hour["request"] for hour in look["hours"]]).json()
    for ours, api in zip(look["hours"], predicted["predictions"], strict=True):
        assert all(same(ours[name], api[name]) for name in ("rentals", "low", "high")), (ours, api)
    assert same(now["rentals"], explained["prediction"]["rentals"])
    assert same(look["explanation"]["average_hour"], explained["average_hour"])
    ours, api = look["explanation"]["contributions"], explained["contributions"]
    for part, other in zip(ours, api, strict=True):
        assert part["group"] == other["group"], (ours, api)
        assert part["value"] == other["value"], (ours, api)
        assert same(part["bikes"], other["bikes"]), (ours, api)
