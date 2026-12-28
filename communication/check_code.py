"""
Checks that the code of the article and of the README is the code of the repo.

    python -m communication.check_code

In the article, a line like "Filename: app/main.py" says where the next block comes from. Each piece
of that block, between two "--snip--", has to be in the file with the same lines and in the same
order. The requests with curl have to be the examples of the API, because the answers that the
article shows come from those examples.

Nobody renders the README, so this file also asks the API for the answers that the README shows, and
looks for each file of its tree.
"""

import json
import logging
import re
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from app.main import app
from app.models import bike_sharing, rental_hour

ROOT = Path(__file__).parents[1]
ARTICLE = ROOT / "communication" / "bikesharing_api.qmd"
README = ROOT / "README.md"
EXAMPLES = {
    "/predict": [bike_sharing.EXAMPLE],
    "/v2/predict": [rental_hour.EXAMPLE],
    "/v2/explain": rental_hour.EXAMPLE,
}

# The name of a file with its link, and the block that follows
BLOCK = re.compile(r"^File(?:name)?: \[`(.+?)`\]\((.+?)\)\s*^```\w+\n(.*?)^```$", re.M | re.S)
CURL = re.compile(r"^curl -X POST \"http://127\.0\.0\.1:8000(.+?)\".*?-d '(.*?)'", re.M | re.S)
JSON = re.compile(r"^```json\n(.*?)^```$", re.M | re.S)
LINK = re.compile(r"https://github\.com/jospablo777/ml_model_api/blob/main/([\w./-]+)")
# The links and the pictures of the README begin in the root of the repo
LOCAL_LINK = re.compile(r"(?:\]\(|src=\"|srcset=\")(?!https?:|#)([^)\"]+)")
TREE_LINE = re.compile(r"^((?:│   |    )*)[├└]── (\S+)", re.M)


def read_source(path: str) -> str:
    text = (ROOT / path).read_text()
    if path.endswith(".ipynb"):
        cells = json.loads(text)["cells"]
        text = "\n\n".join("".join(cell["source"]) for cell in cells if cell["cell_type"] == "code")
    return f"\n{text}\n"


def split_pieces(block: str) -> Iterator[str]:
    """The parts of a block between the snips, without the numbers of the annotations."""
    block = re.sub(r" *# <\d+>$", "", block, flags=re.M)
    for piece in re.split(r"^ *(?:#|//) --snip--$", block, flags=re.M):
        if piece.strip():
            yield piece.strip("\n")


def check_article(article: str) -> Iterator[str]:
    for path, link, block in BLOCK.findall(article):
        if LINK.fullmatch(link) is None or not link.endswith(f"/{path}"):
            yield f"{path} has the link of another file: {link}"
        source, position = read_source(path), 0
        for piece in split_pieces(block):
            found = source.find(f"\n{piece}\n", position)
            if found < 0:
                yield f"{path} doesn't have these lines, or not in this order:\n{piece}\n"
            else:
                position = found + len(piece)

    for path, body in CURL.findall(article):
        if json.loads(body) != EXAMPLES[path]:
            yield f"The request to {path} isn't the example of the API"


def check_readme(readme: str) -> Iterator[str]:
    # Each processor can give another last decimal
    def parse(text: str) -> Any:
        return json.loads(text, parse_float=lambda number: round(float(number), 6))

    with TestClient(app) as client:
        # Without this line, each request would print its log between the problems
        logging.getLogger("app.requests").disabled = True
        for path, body in CURL.findall(readme):
            answer = client.post(path, json=json.loads(body))
            if answer.is_error:
                yield f"The API rejects the request of the README to {path}: {answer.text}"
        answers = [parse(client.post(path, json=body).text) for path, body in EXAMPLES.items()]

    for block in JSON.findall(readme):
        if parse(block) not in [*EXAMPLES.values(), *answers]:
            yield f"The README shows a JSON that isn't an example or its answer:\n{block}"
    summary = answers[-1]["summary"]
    if summary not in readme:
        yield f"The README doesn't have the summary of the API:\n{summary}"

    for path in [*LOCAL_LINK.findall(readme), *read_tree(readme)]:
        if not (ROOT / path).exists():
            yield f"The README says that {path} exists"


def read_tree(readme: str) -> Iterator[str]:
    folders: list[str] = []
    for indentation, name in TREE_LINE.findall(readme):
        # Each level has 4 characters
        folders = [*folders[: len(indentation) // 4], name.rstrip("/")]
        yield "/".join(folders)


def main() -> None:
    article, readme = ARTICLE.read_text(), README.read_text()
    links = LINK.findall(article + readme)
    problems = [
        *check_article(article),
        *check_readme(readme),
        *(
            f"{path} has a link, and it doesn't exist"
            for path in links
            if not (ROOT / path).exists()
        ),
    ]
    print(*problems, sep="\n")
    print(
        f"{len(BLOCK.findall(article))} blocks of code, {len(CURL.findall(article + readme))} "
        f"requests, {len(JSON.findall(readme))} answers, {len(list(read_tree(readme)))} files of "
        f"the tree and {len(links)} links, with {len(problems)} problems"
    )
    sys.exit(bool(problems))


if __name__ == "__main__":
    main()
