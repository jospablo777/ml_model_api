# /// script
# requires-python = ">=3.14"
# dependencies = ["fonttools>=4.62", "uharfbuzz>=0.54"]
# ///
"""
Draws the diagrams of the tutorial, each one for light and dark mode, for a computer and a phone.

    uv run communication/diagrams/draw.py

The images go to communication/img/diagrams. If you want to change a diagram, change its function in
computer.py and in phone.py, and run the command again. Only this script needs the two packages
above, so uv installs them in an environment of its own.
"""

from pathlib import Path

# Each of these files adds its diagrams to the list when we import it
import computer  # noqa: F401
import phone  # noqa: F401
from canvas import DIAGRAMS, Canvas

OUTPUT = Path(__file__).parents[1] / "img" / "diagrams"


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for name, width, height, title, description, draw in DIAGRAMS:
        for dark in (False, True):
            canvas = Canvas(width, height, title, description, dark)
            draw(canvas)
            canvas.save(OUTPUT / f"{name}-{'dark' if dark else 'light'}.svg")
        print(name)


if __name__ == "__main__":
    main()
