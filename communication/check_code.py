"""
Checks that the code of the article is the code of the repo.

    python -m communication.check_code

In the article, a line like "Filename: app/main.py" says where the next block comes from. Each piece
of that block, between two "--snip--", has to be in the file with the same lines and in the same
order. The requests with curl have to be the examples of the API, because the answers that the
article shows come from those examples.
"""

import json
import re
import sys
from collections.abc import Iterator
from pathlib import Path

from app.models import bike_sharing, rental_hour

ROOT = Path(__file__).parents[1]
ARTICLE = ROOT / "communication" / "bikesharing_api.qmd"
EXAMPLES = {"/predict": bike_sharing.EXAMPLE, "/v2/predict": rental_hour.EXAMPLE}

# The name of a file with its link, and the block that follows
BLOCK = re.compile(r"^File(?:name)?: \[`(.+?)`\]\((.+?)\)\s*^```\w+\n(.*?)^```$", re.M | re.S)
CURL = re.compile(r"^curl -X POST \"http://127\.0\.0\.1:8000(.+?)\".*?-d '(.*?)'", re.M | re.S)
LINK = re.compile(r"https://github\.com/jospablo777/ml_model_api/blob/main/([\w./-]+)")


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


def find_problems(article: str) -> Iterator[str]:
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
        if json.loads(body) != [EXAMPLES[path]]:
            yield f"The request to {path} isn't the example of the API"

    for path in LINK.findall(article):
        if not (ROOT / path).exists():
            yield f"The article has a link to {path}, and that file doesn't exist"


def main() -> None:
    article = ARTICLE.read_text()
    problems = list(find_problems(article))
    print(*problems, sep="\n")
    print(
        f"{len(BLOCK.findall(article))} blocks of code, {len(CURL.findall(article))} requests and "
        f"{len(LINK.findall(article))} links of the article, with {len(problems)} problems"
    )
    sys.exit(bool(problems))


if __name__ == "__main__":
    main()
