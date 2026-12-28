"""
The charts of the article.

The article calls these functions while Quarto renders it, so a chart always shows the data and the
models of the repository. Each one is drawn four times, for light and dark mode, and for a computer
and a phone. On a phone, the letters of the wide version would be too small to read. The images go
to img/charts, and styles/page.lua puts the four of them on the page.

The colors have a meaning in all the charts: red is the reality, teal is the model, and gray or
amber is what we compare them with.
"""

import html
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from functools import wraps
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
import polars as pl
from diagrams.colors import COLORS
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from matplotlib import font_manager
from matplotlib.axes import Axes
from matplotlib.patches import Patch
from matplotlib.patheffects import withStroke

from training.evaluate import EXAM_STARTS

HERE = Path(__file__).parent
OUTPUT = HERE / "img" / "charts"
REGULAR, BOLD = "Work Sans", "Work Sans Bold"
COMPUTER, PHONE = 860, 400  # Pixels of width
EXAMPLE_DAY = date(2012, 6, 25)


@dataclass(frozen=True)
class Look:
    dark: bool
    phone: bool

    def __getitem__(self, color: str) -> str:
        return COLORS[color][self.dark]

    @property
    def suffix(self) -> str:
        return ("-phone" if self.phone else "") + ("-dark" if self.dark else "-light")

    def settings(self) -> dict[str, Any]:
        return {
            "font.family": REGULAR,
            "font.size": 14,
            "text.color": self["ink"],
            "figure.dpi": 72,  # With 72, a point of Matplotlib is a pixel of the page
            "figure.facecolor": self["page"],
            "figure.constrained_layout.use": True,
            "figure.constrained_layout.w_pad": 0,
            "figure.constrained_layout.h_pad": 0.03,
            "axes.titlesize": 13,
            "axes.titlecolor": self["soft"],
            "axes.titlepad": 12,
            "axes.titlelocation": "left",
            "axes.labelsize": 13,
            "axes.labelcolor": self["soft"],
            "axes.edgecolor": self["edge"],
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.spines.left": False,
            "axes.axisbelow": True,
            "axes.grid": True,
            "axes.grid.axis": "y",
            "grid.color": self["grid"],
            "grid.linewidth": 1,
            "xtick.color": self["edge"],
            "xtick.labelcolor": self["soft"],
            "xtick.labelsize": 13,
            "xtick.major.size": 5,
            "ytick.labelcolor": self["soft"],
            "ytick.labelsize": 13,
            "ytick.major.size": 0,
            "ytick.major.pad": 8,
            "ytick.alignment": "center",
            "legend.frameon": False,
            "legend.borderpad": 0,
            "legend.borderaxespad": 0,
            "legend.columnspacing": 1.5,
            "legend.handletextpad": 0.5,
            "lines.linewidth": 2 if self.phone else 2.5,
            "lines.solid_capstyle": "round",
            "lines.solid_joinstyle": "round",
            "svg.fonttype": "path",
            # Matplotlib names the parts of the file at random. With a fixed text, the same data
            # always gives the same file
            "svg.hashsalt": "bikes",
        }


def register_fonts(folder: str) -> None:
    """Our font has all the weights in a single file, and Matplotlib only reads the first one."""
    for name, weight in ((REGULAR, 450), (BOLD, 640)):
        font = TTFont(HERE / "diagrams" / "fonts" / "WorkSans.ttf")
        instancer.instantiateVariableFont(font, {"wght": weight}, inplace=True)
        # Matplotlib looks for a font by its family (1 and 16), and the SVG tells the letters of two
        # fonts apart by the last name (6)
        for number, text in ((1, name), (16, name), (6, name.replace(" ", ""))):
            font["name"].setName(text, number, 3, 1, 0x409)
        font["OS/2"].usWeightClass = 400
        font.save(f"{folder}/{name}.ttf")
        font_manager.fontManager.addfont(f"{folder}/{name}.ttf")


# Python deletes this folder when it closes, and Matplotlib needs the fonts until then
static_fonts = tempfile.TemporaryDirectory()
register_fonts(static_fonts.name)


def chart(name: str, height: int, phone: int, **panels: Any) -> Callable:
    """
    Draws a function four times and stores the images. The function returns the text for the people
    that use a screen reader. height and phone are the pixels of each version.
    """

    def register(draw: Callable[..., str]) -> Callable[..., None]:
        @wraps(draw)
        def draw_all(*data: Any, **options: Any) -> None:
            for look in (Look(dark, narrow) for dark in (False, True) for narrow in (False, True)):
                size = (PHONE, phone) if look.phone else (COMPUTER, height)
                with plt.rc_context(look.settings()):
                    figure, axes = plt.subplots(figsize=[side / 72 for side in size], **panels)
                    description = draw(axes, look, *data, **options)
                    save(figure, f"{name}{look.suffix}.svg", description)

        return draw_all

    return register


def save(figure: plt.Figure, name: str, description: str) -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    path = OUTPUT / name
    figure.savefig(path, transparent=True, metadata={"Date": None})
    plt.close(figure)
    # styles/page.lua reads the description from here
    svg = path.read_text()
    begin = svg.index(">", svg.index("<svg ")) + 1
    path.write_text(f"{svg[:begin]}\n <desc>{html.escape(description)}</desc>{svg[begin:]}")


def label(axes: Axes, x: Any, y: float, text: str, color: str, **options: Any) -> Any:
    """A text at some pixels (dx, dy) of a point."""
    offset = (options.pop("dx", 0), options.pop("dy", 0))
    if options.pop("halo", False):
        # A border with the color of the page, so the line that passes behind doesn't cross the
        # letters
        border = withStroke(linewidth=5, foreground=plt.rcParams["figure.facecolor"])
        options["path_effects"] = [border]
    settings = {"ha": "left", "va": "center", "family": BOLD, "linespacing": 1.1} | options
    return axes.annotate(
        text, (x, y), xytext=offset, textcoords="offset points", color=color,
        annotation_clip=False, zorder=10, **settings,
    )  # fmt: skip


def dot(axes: Axes, x: Any, y: float, color: str) -> None:
    page = plt.rcParams["figure.facecolor"]
    axes.plot([x], [y], "o", color=color, markersize=11, markeredgecolor=page, markeredgewidth=2)


def legend(axes: Axes, handles: list[Any] | None = None, columns: int = 3) -> None:
    """The names of the colors, over the chart."""
    handles = handles or axes.get_legend_handles_labels()[0]
    axes.figure.legend(
        handles=handles, loc="outside upper left", ncols=columns, prop={"family": BOLD, "size": 14},
        handlelength=0.8 if isinstance(handles[0], Patch) else 1.2,
    )  # fmt: skip


def unit(axes: Axes, text: str) -> None:
    """What the vertical axis measures, written over its numbers."""
    title = axes.set_title(text)
    axes.figure.draw_without_rendering()  # Before this line, the numbers don't have a place
    left = axes.get_tightbbox().x0
    title.set_x(axes.transAxes.inverted().transform((left, 0))[0])


def row(axes: Axes, look: Look, place: float, title: str, detail: str) -> None:
    """The name of a horizontal bar, over it."""
    name = label(axes, 0, place, title, look["ink"], dy=20, va="baseline")
    after = name.get_window_extent().width + 8
    label(axes, 0, place, detail, look["soft"], dx=after, dy=20, va="baseline", family=REGULAR,
          size=13, halo=True)  # fmt: skip


def only_bars(axes: Axes, rows: int, longest: float) -> None:
    """Each bar has its number at the end, so the axes would repeat them."""
    axes.set_yticks([])
    axes.set_xticks([])
    axes.set_xlim(0, longest * 1.2)
    axes.set_ylim(-0.25, rows - 0.4)
    axes.spines["bottom"].set_visible(False)


def hour_axis(axes: Axes, look: Look) -> None:
    hours = range(0, 24, 6 if look.phone else 3)
    axes.set_xticks(hours, [f"{hour}:00" for hour in hours])
    axes.set_xlim(-0.5, 23.5)


@chart("two_peaks", height=400, phone=330)
def two_peaks(axes: Axes, look: Look, hours: pl.DataFrame) -> str:
    means = hours.group_by("is_working_day", "hour").agg(pl.col("rentals").mean()).sort("hour")
    work = means.filter(pl.col("is_working_day") == 1)["rentals"]
    rest = means.filter(pl.col("is_working_day") == 0)["rentals"]

    axes.plot(range(24), rest, color=look["arrow"], label="Weekends and holidays")
    axes.plot(range(24), work, color=look["red"], label="Working days")
    for hour in (8, 17):
        dot(axes, hour, work[hour], look["red"])
        text = f"{hour}:00\n{work[hour]:.0f} bikes"
        label(axes, hour, work[hour], text, look["ink"], dx=-12, ha="right", halo=True)
    axes.set_ylim(0, 580)
    hour_axis(axes, look)
    legend(axes)
    unit(axes, "Mean rentals per hour")
    return (
        f"Mean rentals per hour of the day in 2011 and 2012. The working days have two peaks, at "
        f"8:00 with {work[8]:.0f} bikes and at 17:00 with {work[17]:.0f}. The weekends and "
        f"holidays have a single hill, with {rest.max():.0f} bikes at {rest.arg_max()}:00."
    )


@chart("splits", height=540, phone=460, nrows=2)
def splits(axes: np.ndarray, look: Look, hours: pl.DataFrame, studied: pl.Series) -> str:
    """The same bars with the two ways to choose what the model studies."""
    day = hours.with_columns(studied=studied)
    day = day.filter(pl.col("starts_at").dt.date() == EXAMPLE_DAY)
    months = (
        hours.group_by(pl.col("starts_at").dt.truncate("1mo"))
        .agg(pl.col("rentals").mean())
        .sort("starts_at")
        .with_columns(studied=pl.col("starts_at") < EXAM_STARTS)
    )
    titles = (
        "At random: the 24 hours of June 25, 2012",
        "In order of time: the 24 months of the data",
    )
    for panel, table, title in zip(axes, (day, months), titles, strict=True):
        colors = [look["teal"] if known else look["red"] for known in table["studied"]]
        panel.bar(range(24), table["rentals"], 0.78, color=colors)
        panel.set_title(title, family=BOLD, fontsize=15, color=look["ink"], pad=26)
        panel.set_xlim(-0.39, 23.39)
        panel.set_ylim(0, table["rentals"].max())
        panel.set_yticks([])
        panel.tick_params(length=0)
    # The numbers grow away from the bar in the middle, or they would touch each other on a phone
    for hour, side, edge in ((7, "right", 0.39), (8, "center", 0), (9, "left", -0.39)):
        bikes = day["rentals"][hour]
        label(axes[0], hour + edge, bikes, str(bikes), look["ink"], dy=10, ha=side)

    step = 6 if look.phone else 3
    names = (
        [f"{hour}:00" for hour in range(24)],
        [f"{month:%b %Y}" for month in months["starts_at"]],
    )
    for panel, texts in zip(axes, names, strict=True):
        panel.set_xticks([bar - 0.39 for bar in range(0, 24, step)], texts[::step], ha="left")
    axes[0].figure.get_layout_engine().set(hspace=0.1)
    legend(
        axes[0],
        [Patch(color=look["teal"], label="The model studies"),
         Patch(color=look["red"], label="The exam")],
    )  # fmt: skip
    asked = [f"{hour}:00" for hour in day.filter(~pl.col("studied"))["hour"]]
    return (
        "Two groups of 24 bars. The first one has the hours of June 25, 2012, with a split at "
        f"random. The exam asks for {', '.join(asked[:-1])} and {asked[-1]}, and the model studied "
        f"the other hours of the same day. At 7:00 there were {day['rentals'][7]} bikes, at 8:00 "
        f"{day['rentals'][8]}, and at 9:00 {day['rentals'][9]}. The second group has the months "
        "of 2011 and 2012, with a split in order of time. The model studies until July 2012, and "
        "the exam asks for August to December."
    )


@chart("exam", height=270, phone=270)
def exam(axes: Axes, look: Look, grades: list[tuple[str, str, float, str]]) -> str:
    """Each row has the name of a model, its exam, its error and its color."""
    for place, (name, what, error, color) in enumerate(reversed(grades)):
        # The grade of the easy exam doesn't count, so its bar is empty
        inside = look["page"] if what == "hours at random" else look[color]
        axes.barh(place, error, 0.34, color=inside, edgecolor=look[color], linewidth=2)
        label(axes, error, place, f"{error:.0f} bikes", look["ink"], dx=10)
        row(axes, look, place, name, what)
    only_bars(axes, len(grades), max(error for _, _, error, _ in grades))
    rows = "; ".join(f"{name}, {what}: {error:.0f} bikes" for name, what, error, _ in grades)
    return f"Error (RMSE) of each model in its exam. {rows}."


@chart("reality", height=430, phone=330)
def reality(axes: Axes, look: Look, predicted: pl.DataFrame) -> str:
    """Some days of the exam. Between them, hurricane Sandy closed the service."""
    # The hours without data have to be in the table, or the lines would cross the hole
    table = predicted.sort("starts_at").upsample("starts_at", every="1h")
    time = table["starts_at"].to_numpy()
    width = 1.4 if look.phone else 2.5
    band = axes.fill_between(
        time, table["low"].to_numpy(), table["high"].to_numpy(),
        color=look["teal"], alpha=0.25, linewidth=0, label="Interval",
    )  # fmt: skip
    (model,) = axes.plot(
        time, table["prediction"], color=look["teal"], linewidth=width, label="Prediction"
    )
    (real,) = axes.plot(time, table["rentals"], color=look["red"], linewidth=width, label="Reality")
    axes.set_ylim(0, None)
    axes.set_xlim(time[0], time[-1])
    days = table.filter(pl.col("starts_at").dt.hour() == 0)["starts_at"]
    days = days[:: 3 if look.phone else 1]
    axes.set_xticks(days.to_numpy(), [f"{day:%b} {day.day}" for day in days], ha="left")

    closed = table.filter(pl.col("rentals").is_null())["starts_at"]
    middle, top = closed.to_numpy()[len(closed) // 2], axes.get_ylim()[1]
    label(axes, middle, top * 0.6, "Hurricane\nSandy", look["ink"], ha="center", halo=True)
    legend(axes, [real, model, band])
    unit(axes, "Rentals per hour")

    inside = predicted.select(pl.col("rentals").is_between(pl.col("low"), pl.col("high")).mean())
    back = predicted.filter(pl.col("starts_at").dt.date() == closed.max().date())
    back = back.sort("prediction").row(-1, named=True)
    first, last = table["starts_at"][0], table["starts_at"][-1]
    return (
        f"Rentals of each hour from {first:%B} {first.day} to {last:%B} {last.day}, {last.year}, "
        "against the predictions of a model that studied until July. The prediction follows the "
        f"two peaks of the working days and the hills of the weekends, and {inside.item():.0%} of "
        f"the hours are inside of its interval. Hurricane Sandy closed the service for "
        f"{len(closed)} hours. On the evening when it came back, at {back['starts_at']:%H:%M}, the "
        f"model expected {back['prediction']:.0f} rentals and there were {back['rentals']}."
    )


@chart("explanation", height=390, phone=390)
def explanation(axes: Axes, look: Look, explained: dict[str, Any], real: int) -> str:
    """From the average hour to our prediction, one group at a time."""
    names = {
        "day": "The day",
        "hour": "The hour",
        "weather": "The weather",
        "temperature": "The temperature",
    }
    steps = [(names[p["group"]], p["value"], p["bikes"]) for p in explained["contributions"]]
    start, end = explained["average_hour"], explained["prediction"]["rentals"]
    month = explained["compared_with"].removeprefix("the average hour of ")
    last = len(steps) + 1

    def step_down(x: float, place: float) -> None:
        axes.plot([x, x], [place + 0.83, place], color=look["arrow"], linewidth=1.2, zorder=0)

    axes.barh(last, start, 0.34, color=look["arrow"])
    label(axes, start, last, f"{start:.0f}", look["ink"], dx=10)
    row(axes, look, last, "The average hour", month)
    now = start
    for place, (name, value, bikes) in zip(range(last - 1, 0, -1), steps, strict=True):
        step_down(now, place)
        axes.barh(place, bikes, 0.34, left=now, color=look["teal" if bikes > 0 else "amber"])
        change = f"{bikes:+.0f}".replace("-", "\N{MINUS SIGN}")
        label(axes, max(now, now + bikes), place, change, look["ink"], dx=10)
        row(axes, look, place, name, value)
        now += bikes
    step_down(now, 0)
    axes.barh(0, end, 0.34, color=look["teal"])
    label(axes, end, 0, f"{end:.0f}", look["ink"], dx=10)
    row(axes, look, 0, "Our prediction", f"and {real} real rentals")
    only_bars(axes, last + 1, start)
    parts = ", ".join(f"{name.lower()} ({value}) {bikes:+.0f}" for name, value, bikes in steps)
    return (
        f"The way from the average hour to the prediction. The average hour of {month} has "
        f"{start:.0f} bikes. From there, {parts}. The prediction is {end:.0f}, and there were "
        f"{real} real rentals."
    )


@chart("months", height=430, phone=340)
def months(axes: Axes, look: Look, before: pl.DataFrame, after: pl.DataFrame) -> str:
    """The rentals of each month, and what the model of 2012 expects."""
    rentals = pl.concat([before, after.select("month", "rentals")])
    studied = axes.axvspan(
        before["month"][0], after["month"][0], color=look["node"], linewidth=0, label="It studied"
    )
    (real,) = axes.plot(rentals["month"], rentals["rentals"], color=look["red"], label="Reality")
    (model,) = axes.plot(
        after["month"], after["prediction"], color=look["teal"], label="Prediction"
    )
    first = after.filter("alarm").row(0, named=True)
    dot(axes, first["month"], first["rentals"], look["red"])
    below = -30 if look.phone else -46
    axes.annotate(
        "The alarm rings", (first["month"], first["rentals"]), xytext=(20, below),
        textcoords="offset points", family=BOLD, color=look["ink"], ha="left", va="center",
        arrowprops={"arrowstyle": "-", "color": look["arrow"], "shrinkA": 2, "shrinkB": 8},
    )  # fmt: skip
    high = after.sort("rentals").row(-1, named=True)
    axes.set_ylim(0, high["rentals"] * 1.06)
    axes.margins(x=0.01)
    years = [date(year, 1, 1) for year in range(2011, 2028, 4 if look.phone else 2)]
    axes.set_xticks(years, [str(year.year) for year in years])
    axes.set_xlim(before["month"][0], date(2027, 1, 1))
    legend(axes, [real, model, studied])
    unit(axes, "Mean rentals per hour of each month")
    last = after["month"][-1]
    return (
        f"Mean rentals per hour of each month from January 2011 to {last:%B %Y}, and what the "
        "model of 2012 expects from 2013. The prediction repeats 2012 every year, and the reality "
        f"grows up to {high['rentals']:.0f} rentals per hour in {high['month']:%B %Y}, with a fall "
        f"in 2020. The alarm rings in {first['month']:%B %Y}."
    )


@chart("policies", height=410, phone=350)
def policies(axes: Axes, look: Look, errors: pl.DataFrame) -> str:
    """The mean error of each year with the three ways to maintain a model."""
    for name, color, text in (
        ("frozen", "arrow", "Frozen in 2012"),
        ("scaled", "amber", "With a correction"),
        ("retrained", "teal", "Trained every month"),
    ):
        axes.plot(errors["year"], errors[name] * 100, color=look[color], label=text)
    axes.yaxis.set_major_formatter(lambda value, _: f"{value:.0f}%")
    axes.set_ylim(0, 78)
    axes.set_xticks(range(errors["year"][0], errors["year"][-1] + 1, 3 if look.phone else 1))
    legend(axes, columns=2 if look.phone else 3)
    unit(axes, "Mean error of the months of each year")
    worst = errors.filter(pl.col("year") == 2020).row(0, named=True)
    end = errors.row(-1, named=True)
    return (
        "Mean error of the months of each year, from 2013 to 2026. The frozen model goes from "
        f"{errors['frozen'][0]:.0%} to {end['frozen']:.0%}. The model with a correction and the "
        f"one that we train every month stay close to 20%, and in 2020 they fail more than the "
        f"frozen one: {worst['scaled']:.0%} and {worst['retrained']:.0%} against "
        f"{worst['frozen']:.0%}."
    )


@chart("routine", height=390, phone=330)
def routine(axes: Axes, look: Look, shares: pl.DataFrame, old: int, new: int) -> str:
    """The hours of a working day in two years. Each line adds up to 100%."""
    percent = {}
    for year, color in ((old, "arrow"), (new, "red")):
        percent[year] = shares.filter(pl.col("year") == year).sort("hour")["share"].to_numpy() * 100
        peak = percent[year][8]
        axes.plot(range(24), percent[year], color=look[color], label=str(year))
        dot(axes, 8, peak, look[color])
        label(axes, 8, peak, f"{peak:.1f}%", look["ink"], dx=12, halo=True)
    axes.yaxis.set_major_formatter(lambda value, _: f"{value:.0f}%")
    axes.set_ylim(0, 12.5)
    hour_axis(axes, look)
    legend(axes)
    unit(axes, "Part of the rentals of a working day")
    afternoon = {year: values[15:17].sum() for year, values in percent.items()}
    return (
        f"Part of the rentals in each hour of the working days, in {old} and in {new}. The peak of "
        f"8:00 goes from {percent[old][8]:.1f}% to {percent[new][8]:.1f}%, and the hours of 15:00 "
        f"and 16:00 go from {afternoon[old]:.1f}% to {afternoon[new]:.1f}% together."
    )


@chart("waits", height=400, phone=340)
def waits(axes: Axes, look: Look, measured: pl.DataFrame) -> str:
    """What each new client waited while the model worked."""
    longest = {}
    for name, color, text in (("async-def", "red", "async def"), ("def", "teal", "def")):
        clients = measured.filter(pl.col("endpoint") == name)
        waited, arrived = clients["waited"], clients["arrived"]
        longest[name] = waited.max()
        axes.plot(arrived, waited, "o-", color=look[color], markersize=6 if look.phone else 8,
                  linewidth=2, label=text)  # fmt: skip
        label(axes, arrived[waited.arg_max()], longest[name], f"{longest[name]:.2f} seconds",
              look["ink"], dx=12, dy=5, halo=True)  # fmt: skip
    axes.set_xlabel("Second when the client arrives")
    axes.set_ylim(-0.03, 1.02)
    axes.set_xlim(0, 1.25)
    legend(axes)
    unit(axes, "Seconds of waiting")
    return (
        f"Waiting time of {clients.height} clients that arrive one after the other while the API "
        "works with a request of 150,000 rows. With async def the first one waits "
        f"{longest['async-def']:.2f} seconds, and the wait goes down in a straight line until the "
        f"big request ends. With def the longest wait is {longest['def']:.2f} seconds, and after "
        "half a second the clients almost don't wait."
    )
