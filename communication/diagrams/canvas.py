"""
The tools that draw the diagrams of the tutorial.

A diagram is a function that receives a Canvas and puts boxes, arrows, icons and text on it. We
call each function twice, with the light colors and with the dark ones, so both versions always say
the same.

The text of the diagrams is stored as shapes. When a browser shows an SVG as an image, it doesn't
load the fonts that the image asks for. With shapes, the diagram looks the same everywhere, and
that includes the README on GitHub.
"""

import html
import re
from base64 import b64encode
from collections.abc import Callable
from contextlib import contextmanager
from functools import cache
from pathlib import Path
from typing import NamedTuple

import uharfbuzz
from colors import COLORS
from fontTools.pens.svgPathPen import SVGPathPen

HERE = Path(__file__).parent
FONTS = {
    "sans": HERE / "fonts" / "WorkSans.ttf",
    "code": HERE / "fonts" / "JetBrainsMono.ttf",
    # Work Sans has no Japanese letters. This file only has the ones of our order of enchiladas.
    "japanese": HERE / "fonts" / "NotoSansJP-order.ttf",
}
UNITS = 1000  # The three fonts draw their letters on a square of 1000 units
DIAGRAMS = []


class Diagram(NamedTuple):
    name: str
    width: int
    height: int
    title: str
    description: str
    draw: Callable


def diagram(name, width, height, title, description):
    """Adds a function to the list of diagrams that we draw."""

    def register(function):
        DIAGRAMS.append(Diagram(name, width, height, title, description, function))
        return function

    return register


@cache
def font(family, weight):
    result = uharfbuzz.Font(uharfbuzz.Face(uharfbuzz.Blob.from_file_path(FONTS[family])))
    result.set_variations({"wght": weight})
    return result


@cache
def shape(text, family, weight):
    """
    Finds the letters of a text and where each of them goes. HarfBuzz, the library that does it in
    most browsers too, takes care of the space between pairs like "To" or "AV".
    """
    buffer = uharfbuzz.Buffer()
    buffer.add_str(text)
    buffer.guess_segment_properties()
    # Without this line, JetBrains Mono joins pairs of characters like -> in a single symbol
    uharfbuzz.shape(font(family, weight), buffer, {"liga": family == "sans", "calt": False})
    letters, position = [], 0
    for info, place in zip(buffer.glyph_infos, buffer.glyph_positions, strict=True):
        letters.append((info.codepoint, position + place.x_offset))
        position += place.x_advance
    return letters, position


def width_of(text, size=17, weight=500, family="sans"):
    """The space that a line of text needs, to draw a box around it."""
    return shape(text, family, weight)[1] * size / UNITS


@cache
def outline(letter, family, weight):
    pen = SVGPathPen(None, ntos=lambda number: str(round(number)))
    font(family, weight).draw_glyph_with_pen(letter, pen)
    return pen.getCommands()


@cache
def artwork(folder, name):
    """Returns the drawing inside an SVG file, without the <svg> tag around it."""
    text = (HERE / folder / f"{name}.svg").read_text()
    inside = re.search(r"<svg[^>]*>(.*)</svg>", text, re.S).group(1)
    inside = re.sub(r"<title>.*?</title>|<path stroke=\"none\"[^>]*/>", "", inside, flags=re.S)
    return re.sub(r"\s+", " ", inside).strip()


@cache
def embedded(name):
    """Returns an image of irasutoya/ as text, which is the way to store it inside of an SVG."""
    data = (HERE / "irasutoya" / f"{name}.webp").read_bytes()
    return f"data:image/webp;base64,{b64encode(data).decode()}"


class Canvas:
    def __init__(self, width, height, title, description, dark=False):
        self.width, self.height = width, height
        self.title, self.description = title, description
        self.dark = dark
        self.shapes = []
        self.letters = {}
        self.pictures = set()

    def color(self, name):
        if name is None:
            return "none"
        return COLORS[name][self.dark] if name in COLORS else name

    def add(self, shape):
        self.shapes.append(shape)

    @contextmanager
    def group(self, x=0, y=0, scale=1, turn=0, opacity=1, clip=None):
        """
        Draws what is inside of the "with" in another place, with another size. clip is an SVG path,
        and what falls outside of it isn't visible.
        """
        extra = f' opacity="{opacity:g}"' if opacity != 1 else ""
        spin = f" rotate({turn:g})" if turn else ""
        if clip:
            name = f"clip{len(self.shapes)}"
            self.add(f'<clipPath id="{name}"><path d="{clip}"/></clipPath>')
            extra += f' clip-path="url(#{name})"'
        self.add(f'<g transform="translate({x:g} {y:g}) scale({scale:g}){spin}"{extra}>')
        yield
        self.add("</g>")

    def _paint(self, fill, stroke, line, dash=None):
        paint = f'fill="{self.color(fill)}"'
        if stroke:
            paint += (
                f' stroke="{self.color(stroke)}" stroke-width="{line:g}" '
                f'stroke-linecap="round" stroke-linejoin="round"'
            )
            if dash:
                paint += f' stroke-dasharray="{dash}"'
        return paint

    def box(self, x, y, width, height, fill="card", radius=10, stroke=None, dash=None, line=2):
        self.add(
            f'<rect x="{x:g}" y="{y:g}" width="{width:g}" height="{height:g}" rx="{radius:g}" '
            f"{self._paint(fill, stroke, line, dash)}/>"
        )

    def circle(self, x, y, radius, fill, stroke=None, line=2):
        self.add(
            f'<circle cx="{x:g}" cy="{y:g}" r="{radius:g}" {self._paint(fill, stroke, line)}/>'
        )

    def ellipse(self, x, y, wide, tall, fill, stroke=None, line=2):
        self.add(
            f'<ellipse cx="{x:g}" cy="{y:g}" rx="{wide:g}" ry="{tall:g}" '
            f"{self._paint(fill, stroke, line)}/>"
        )

    def path(self, commands, fill=None, stroke=None, line=2, dash=None):
        """Draws the commands of an SVG path."""
        self.add(f'<path d="{commands}" {self._paint(fill, stroke, line, dash)}/>')

    def text(self, x, y, text, size=17, weight=500, color="ink", align="middle", family="sans"):
        """Writes one line of text. y is the line where the letters stand."""
        letters, width = shape(text, family, weight)
        scale = size / UNITS
        x -= {"start": 0, "middle": width / 2, "end": width}[align] * scale
        uses = []
        for letter, position in letters:
            path = outline(letter, family, weight)
            if path:
                name = f"{family[0]}{weight}-{letter}"
                self.letters[name] = path
                uses.append(f'<use href="#{name}" x="{position}"/>')
        self.add(
            f'<g fill="{self.color(color)}" transform="translate({x:.1f} {y:.1f}) '
            f'scale({scale:.4f} {-scale:.4f})">{"".join(uses)}</g>'
        )

    def lines(self, x, y, lines, size=17, space=1.35, **options):
        """Writes several lines of text, centered around y."""
        first = y - (len(lines) - 1) * size * space / 2 + size * 0.35
        for number, line in enumerate(lines):
            self.text(x, first + number * size * space, line, size=size, **options)

    def bubble(self, x, y, lines, tail, size=17, weight=600, family="sans", fill="page"):
        """
        Writes what somebody says. x and y are the center of the bubble, and its tail ends in the
        point that we give.
        """
        width = max(width_of(line, size, weight, family) for line in lines) + 40
        height = size * (1 + 1.35 * (len(lines) - 1)) + 27
        left, top, bottom = x - width / 2, y - height / 2, y + height / 2
        end_x, end_y = tail
        base = min(max(end_x, left + 34), left + width - 34)
        self.path(
            f"M{left + 14:g} {top:g}H{left + width - 14:g}q14 0 14 14V{bottom - 14:g}q0 14 -14 14"
            f"H{base + 11:g}L{end_x:g} {end_y:g}L{base - 11:g} {bottom:g}H{left + 14:g}"
            f"q-14 0 -14 -14V{top + 14:g}q0 -14 14 -14Z",
            fill,
            "ink",
            2.2,
        )
        self.lines(x, y, lines, size, weight=weight, family=family)

    def icon(self, name, x, y, size=40, color="ink", line=1.6):
        """Draws an icon of Tabler with its center in x, y."""
        self.add(
            f'<g transform="translate({x - size / 2:g} {y - size / 2:g}) scale({size / 24:.4f})" '
            f'fill="none" stroke="{self.color(color)}" stroke-width="{line}" '
            f'stroke-linecap="round" stroke-linejoin="round">{artwork("icons", name)}</g>'
        )

    def logo(self, name, x, y, size=40, color="ink"):
        """Draws a logo of Simple Icons with its center in x, y."""
        self.add(
            f'<g transform="translate({x - size / 2:g} {y - size / 2:g}) scale({size / 24:.4f})" '
            f'fill="{self.color(color)}">{artwork("logos", name)}</g>'
        )

    def picture(self, name, x, y, size):
        """Draws an image of irasutoya/ with its center in x, y. size is its longest side."""
        self.pictures.add(name)
        self.add(
            f'<use href="#{name}" transform="translate({x - size / 2:g} {y - size / 2:g}) '
            f'scale({size / 100:g})"/>'
        )

    def arrow(self, *points, color="arrow", line=3, head=True, dash=None, corner=12):
        """Draws a line through the points, with round corners and an arrow head at the end."""
        # When an arrow is straight, two of its points can be the same. We keep one.
        points = [
            point
            for point, before in zip(points, [None, *points[:-1]], strict=True)
            if point != before
        ]
        path = f"M{points[0][0]:g} {points[0][1]:g}"
        for before, here, after in zip(points, points[1:], points[2:], strict=False):
            start = self._towards(here, before, corner)
            end = self._towards(here, after, corner)
            path += f"L{start[0]:g} {start[1]:g}Q{here[0]:g} {here[1]:g} {end[0]:g} {end[1]:g}"
        self.path(path + f"L{points[-1][0]:g} {points[-1][1]:g}", None, color, line, dash)
        if head:
            self._head(points[-2], points[-1], color, line)

    def curve(self, start, bend, end, color="arrow", line=3, dash=None, head=True):
        """
        Draws a curved arrow. The line leaves start in the direction of bend, and it comes to end
        from there too.
        """
        (x0, y0), (x1, y1), (x, y) = start, bend, end
        self.path(f"M{x0:g} {y0:g}Q{x1:g} {y1:g} {x:g} {y:g}", None, color, line, dash)
        if head:
            self._head(bend, end, color, line)

    def _head(self, before, tip, color, line):
        # Two short lines that start at the tip and open 45 degrees to each side
        x, y = tip
        near = self._towards(tip, before, 1)
        dx, dy = x - near[0], y - near[1]
        size = 2.6 * line
        (x1, y1), (x2, y2) = [
            (x - size * (dx + side * dy), y - size * (dy - side * dx)) for side in (1, -1)
        ]
        self.path(f"M{x1:g} {y1:g}L{x:g} {y:g}L{x2:g} {y2:g}", None, color, line)

    @staticmethod
    def _towards(start, end, distance):
        """The point at a distance from start, on the way to end."""
        dx, dy = end[0] - start[0], end[1] - start[1]
        length = (dx**2 + dy**2) ** 0.5
        step = min(distance, length / 2) / length
        return start[0] + dx * step, start[1] + dy * step

    def mark(self, x, y, good=True, size=30):
        """A circle with a check when something passes, and with an x when it doesn't."""
        self.circle(x, y, size / 2, "teal" if good else "red")
        self.icon("check" if good else "x", x, y, size * 0.7, "on panel", line=3)

    def save(self, path):
        # The letters and the pictures go in the file once, and each use refers to them
        shared = "".join(f'<path id="{name}" d="{d}"/>' for name, d in self.letters.items())
        for name in sorted(self.pictures):
            shared += f'<image id="{name}" width="100" height="100" href="{embedded(name)}"/>'
        path.write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.width} {self.height}" '
            f'width="{self.width}" height="{self.height}" role="img">'
            f"<title>{html.escape(self.title)}</title>"
            f"<desc>{html.escape(self.description)}</desc>"
            f"<defs>{shared}</defs>{''.join(self.shapes)}</svg>\n"
        )
