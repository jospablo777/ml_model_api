"""Choose the version that answers the requests.

python -m training.promote 2.0.0        a version that follows the rule
python -m training.promote --rollback   the previous one, without conditions
"""

import argparse

from app.models.model_metadata import ModelMetadata, Production
from app.services.ml_model import read_metadata, read_production
from app.settings import settings

# The table is free. A model has to earn its place with 20% less error
BEAT_THE_TABLE = 0.80
# A smaller difference can be luck, and each change of model has a cost for the clients
BEAT_PRODUCTION = 0.95
# In bikes. An average hour of the exam has 250 rentals, so this is 10%
MOST_BIAS = 25


def problems(candidate: ModelMetadata, current: ModelMetadata) -> list[str]:
    """The reasons to keep the current version. An empty list means that the candidate wins."""
    exam = candidate.exam
    checks = {
        f"its error is {exam.rmse}, and the table has {candidate.exam_of_the_table.rmse}": (
            exam.rmse <= BEAT_THE_TABLE * candidate.exam_of_the_table.rmse
        ),
        f"its error is {exam.rmse}, and {current.version} has {current.exam.rmse}": (
            exam.rmse <= BEAT_PRODUCTION * current.exam.rmse
        ),
        f"it misses {exam.bias} bikes on average": abs(exam.bias) <= MOST_BIAS,
        f"it has {exam.negatives} negative predictions": exam.negatives == 0,
    }
    return [problem for problem, passed in checks.items() if not passed]


def promote(version: str) -> None:
    current = read_production()
    found = problems(read_metadata(version), read_metadata(current.version))
    if found:
        raise SystemExit(f"{current.version} stays in production. {version}: {'; '.join(found)}")
    write_production(Production(version=version, previous=current.version))


def rollback() -> None:
    current = read_production()
    if current.previous is None:
        raise SystemExit(f"{current.version} doesn't have a previous version")
    write_production(Production(version=current.previous, previous=current.version))


def write_production(production: Production) -> None:
    file = settings.models_folder / "production.json"
    file.write_text(production.model_dump_json(indent=2) + "\n")
    print(f"{production.version} is in production, and {production.previous} is the way back")


def main() -> None:
    parser = argparse.ArgumentParser(description="Choose the version that answers the requests")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("version", nargs="?", help="a version that has to follow the rule")
    group.add_argument("--rollback", action="store_true", help="go back to the previous version")
    arguments = parser.parse_args()
    rollback() if arguments.rollback else promote(arguments.version)


if __name__ == "__main__":
    main()
