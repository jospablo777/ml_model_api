"""
What the article asks to our code while Quarto renders it.

The answers of the API, the output of the tests and the numbers of the tables come from here, so
they are the ones that a reader gets with the same code.
"""

import json
import logging
import os
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from textwrap import fill
from typing import Any

import numpy as np
import polars as pl
from fastapi.testclient import TestClient
from sklearn.model_selection import train_test_split

from app.main import app
from app.models import bike_sharing, rental_hour
from app.services.ml_model import load_model
from training.evaluate import (
    predict_exam,
    predict_folds,
    predict_with_table,
    root_errors,
    split_exam,
)
from training.recipes import POISSON, PROTOTYPE, PROTOTYPE_FEATURES

REQUEST, HOUR = bike_sharing.EXAMPLE, rental_hour.EXAMPLE
ROOT = Path(__file__).parents[1]
PROTOTYPE_FILE = ROOT / "predictive_models" / "catboost_model_19Dec2024.cbm"
TEMPORARY = TemporaryDirectory()  # Python deletes it when the render ends

client = TestClient(app)
client.__enter__()  # The app starts here, and with it the model
# Without this line, each request would print its log in the middle of the page
logging.getLogger("app.requests").disabled = True


def check(text: str, value: float) -> None:
    """Stop the render if a number that we wrote in the article isn't the one of the code."""
    decimals = len(text.partition(".")[2])
    if f"{value:,.{decimals}f}" != text:
        raise ValueError(f"The article says {text}, and the code says {value}")


def ask(path: str, body: Any) -> Any:
    return client.post(path, json=body).json()


def show_json(value: Any) -> None:
    """Print a value as a block of code, with the short lists in one line."""

    def write(value: Any, indent: str = "") -> str:
        inside = indent + "  "
        if isinstance(value, dict):
            lines = (f"{inside}{json.dumps(key)}: {write(value[key], inside)}" for key in value)
            return "{\n" + ",\n".join(lines) + f"\n{indent}}}"
        if isinstance(value, list) and any(isinstance(item, dict) for item in value):
            lines = (inside + write(item, inside) for item in value)
            return "[\n" + ",\n".join(lines) + f"\n{indent}]"
        return json.dumps(value, ensure_ascii=False)

    print(f"```json\n{write(value)}\n```")


def show_errors(*changes: dict[str, Any]) -> None:
    """A table with what the API answers to each mistake."""
    print("| The client sends | The API answers |\n| --- | ------- |")
    for change in changes:
        ((field, value),) = change.items()
        problem = ask("/predict", [REQUEST | change])["errors"][0]
        print(f"| `{json.dumps(field)}: {json.dumps(value)}` | `{problem['detail']}` |")


def show_quote(text: str) -> None:
    print(f"> {text}")


def show_what_if(explanation: dict[str, Any]) -> None:
    print("| Change | Bikes | Difference |\n| ------ | --: | --: |")
    for part in explanation["what_if"]:
        change, value = part["change"], part["value"]
        name = value if value.startswith(change) else f"{change} ({value})"
        difference = f"{part['difference']:+.0f}".replace("-", "\N{MINUS SIGN}")
        print(f"| {name} | {part['rentals']:.0f} | {difference} |")


def show_commands(*commands: str, **variables: str) -> None:
    """Run commands in the root of the project, and print them with their output."""
    # Without these variables, pytest takes the width of this terminal and writes the codes of its
    # colors, because Quarto asks for them
    environment = os.environ | {"COLUMNS": "96", "NO_COLOR": "1"} | variables
    lines = []
    for command in commands:
        result = subprocess.run(
            command.split(), cwd=ROOT, env=environment, capture_output=True, text=True
        )
        output = (result.stdout + result.stderr).strip().replace(str(ROOT), "~/ml_model_api")
        lines.append(f"user@user-pc:~/ml_model_api$ {command}")
        lines += [fill(line, 100) for line in output.splitlines()]
    print("```", *lines, "```", sep="\n")


def registry_without(version: str) -> str:
    """A copy of predictive_models/ from the day before a version, to repeat that day."""
    copy = Path(TEMPORARY.name) / "predictive_models"
    ignore = shutil.ignore_patterns(version)
    shutil.copytree(ROOT / "predictive_models", copy, ignore=ignore, dirs_exist_ok=True)
    (copy / "production.json").write_text('{"version": "1.0.0"}')
    return str(copy)


def random_split(hours: pl.DataFrame) -> pl.Series:
    """The hours that the prototype studied, with the same function and numbers of the notebook."""
    rows = np.arange(hours.height)
    training, _ = train_test_split(rows, test_size=0.21, random_state=42, stratify=hours["hour"])
    return pl.Series("studied", np.isin(rows, training))


def neighbors(studied: pl.Series) -> float:
    """The part of the questions with a studied hour just before or just after them."""
    near = studied.shift(1, fill_value=False) | studied.shift(-1, fill_value=False)
    return float(near.filter(~studied).mean())


def rmse(predicted: pl.DataFrame) -> float:
    return predicted.select((pl.col("prediction") - pl.col("rentals")).pow(2).mean().sqrt()).item()


def random_exam(hours: pl.DataFrame) -> pl.DataFrame:
    """The predictions of the prototype for the questions of the notebook."""
    questions = hours.filter(~random_split(hours))
    predictions = load_model(str(PROTOTYPE_FILE)).predict(questions.select(PROTOTYPE_FEATURES))
    return questions.with_columns(prediction=predictions)


def fair_exams(hours: pl.DataFrame) -> dict[str, pl.DataFrame]:
    """The predictions for August to December 2012, after studying the months before them."""
    return {
        "prototype": predict_exam(PROTOTYPE, hours),
        "table": predict_with_table(*split_exam(hours)),
        "2.0.0": predict_exam(POISSON, hours),
    }


def add_interval(exam: pl.DataFrame, hours: pl.DataFrame) -> pl.DataFrame:
    """The interval that the folds give, so the hours of the exam don't take part in it."""
    low, high = np.quantile(root_errors(predict_folds(POISSON, hours)), [0.05, 0.95])
    root = pl.col("prediction").sqrt()
    return exam.with_columns(low=(root + low).clip(0).pow(2), high=(root + high).pow(2))
