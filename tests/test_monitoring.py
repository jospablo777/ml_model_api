import io
import zipfile
from dataclasses import replace
from datetime import date, datetime

import polars as pl
import pytest

from monitoring import policies
from monitoring.reality import FIRST_YEAR, PRESENT_WEATHER, count_trips, read_weather
from monitoring.report import compare
from training.data import good_hours, read_hours
from training.recipes import POISSON

OLD_FILE = """Duration,Start date,End date,Member type
679,2013-05-01 08:10:33,2013-05-01 08:21:52,Member
300,2013-05-01 08:59:59,2013-05-01 09:04:59,Casual
"""
NEW_FILE = """"ride_id","rideable_type","started_at","ended_at","member_casual"
"A1","electric_bike","2026-05-01 09:00:00.512","2026-05-01 09:20:00.100","casual"
"""


def test_the_trips_of_the_two_formats():
    file = io.BytesIO()
    with zipfile.ZipFile(file, "w") as zipped:
        zipped.writestr("2013.csv", OLD_FILE)
        zipped.writestr("2026.csv", NEW_FILE)
        zipped.writestr("__MACOSX/._2026.csv", "nothing useful")
    assert count_trips(file.getvalue()).sort("starts_at").rows() == [
        (datetime(2013, 5, 1, 8), 2),
        (datetime(2026, 5, 1, 9), 1),
    ]


def test_the_weather_of_the_airport_speaks_like_our_model():
    names = ["DATE", "temperature", "relative_humidity", "wind_speed", "sky_condition"]
    names += PRESENT_WEATHER
    reports = [
        ["2013-07-01T17:20:00", "24", "60", "2", "02 SCT"],
        ["2013-07-01T17:52:00", "26", "70", "4", "02 SCT"],
        ["2013-07-01T18:52:00", "25", "80", "5", "08 OVC"],
        ["2013-07-01T19:52:00", "22", "95", "5", "08 OVC", "-RA"],
        ["2013-07-01T20:52:00", "22", "99", "0", "00 CLR", "BR"],
    ]
    lines = ["|".join(names), *("|".join(row + [""] * (len(names) - len(row))) for row in reports)]
    weather = read_weather("\n".join(lines).encode()).sort("starts_at")

    # 17:52 in UTC is 13:52 in the summer of Washington
    assert weather["starts_at"].to_list() == [datetime(2013, 7, 1, hour) for hour in range(13, 17)]
    assert weather["weather_code"].to_list() == [1, 2, 3, 2]  # clear, cloudy, rain, mist
    assert weather.row(0, named=True)["temperature_c"] == 25
    assert weather.row(0, named=True)["wind_kmh"] == pytest.approx(3 * 3.6)


@pytest.fixture(scope="module")
def hours() -> pl.DataFrame:
    names = ["weather_code", "temperature_c", "humidity_percent", "wind_kmh", "rentals"]
    return good_hours(read_hours()).select("starts_at", *names)


def test_the_alarm_needs_two_strange_months(hours, new_model):
    summer = hours.filter(
        pl.col("starts_at").is_between(datetime(2012, 5, 1), datetime(2012, 9, 1))
    )
    assert not compare(summer, new_model)["alarm"].any()

    july = pl.col("starts_at").dt.month() == 7
    more_in_july = pl.when(july).then(pl.col("rentals") * 1.5).otherwise("rentals")
    assert not compare(summer.with_columns(rentals=more_in_july), new_model)["alarm"].any()

    always_more = compare(summer.with_columns(pl.col("rentals") * 1.5), new_model)
    assert always_more["alarm"].to_list()[:4] == [False, True, True, True]


def test_the_alarm_sees_wrong_hours_with_a_right_total(hours, new_model):
    # Each hour has the rentals of 12 hours before. The totals are the same, and most of the hours
    # are outside of the interval
    year = hours.filter(pl.col("starts_at").dt.year() == 2012)
    other_routine = year.with_columns(pl.col("rentals").shift(12, fill_value=0))
    months = compare(other_routine, new_model)
    assert months["difference"].abs().max() < 0.2
    assert months["alarm"].to_list()[1:] == [True] * 11


# On the first of February, the trips of January aren't published yet. A test that uses them looks
# better than the reality
def test_the_policies_only_know_what_was_published(hours, monkeypatch):
    quick = replace(POISSON, parameters={**POISSON.parameters, "iterations": 5})
    monkeypatch.setattr(policies, "POISSON", quick)
    # Our data ends in 2012, so we move the calendar to have three new months
    moved = hours.with_columns(pl.col("starts_at").dt.offset_by("3mo"))

    def quiet(month: date) -> pl.DataFrame:
        this_month = pl.col("starts_at").dt.truncate("1mo").dt.date() == month
        return moved.with_columns(rentals=pl.when(this_month).then(1).otherwise("rentals"))

    def february(hours: pl.DataFrame) -> tuple:
        errors = policies.test_policies(hours)
        return errors.row(by_predicate=pl.col("month") == date(2013, 2, 1))

    assert february(quiet(date(2013, 1, 1))) == february(moved)
    assert february(quiet(date(2012, 12, 1))) != february(moved)


def test_the_first_month_has_two_years_to_learn_from(new_model):
    first_month_to_test = 12 * (new_model.metadata.last_hour.year + 1)
    assert first_month_to_test - 12 * FIRST_YEAR >= policies.MONTHS_TO_LEARN
