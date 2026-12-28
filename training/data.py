"""The hours of 2011 and 2012 that UCI publishes, in real units and with their checks.

Fanaee-T, H. (2013). Bike Sharing [Dataset]. UCI Machine Learning Repository.
https://doi.org/10.24432/C5W894 (license CC BY 4.0)
"""

import hashlib
import zipfile
from pathlib import Path

import polars as pl

from app.services.features import hour_features

UCI_FILE = Path(__file__).parents[1] / "data" / "bike_sharing_dataset.zip"
# The hash identifies the bytes of the file. If one of them changes, the training stops
UCI_SHA256 = "b70182d0d0508e9abbb79306ce5c0cec34869000f8220175ac83d11dbe845401"

# Each rule is true for a good row
RULES = {
    "Each hour appears once": pl.col("starts_at").is_unique(),
    "No value is missing": pl.all_horizontal(pl.all().is_not_null()),
    "The temperature is between -30 and 45 °C": pl.col("temperature_c").is_between(-30, 45),
    "The humidity is above 0%": pl.col("humidity_percent").is_between(0, 100, closed="right"),
    "The wind is between 0 and 120 km/h": pl.col("wind_kmh").is_between(0, 120),
    "The weather has a known code": pl.col("weather_code").is_in([1, 2, 3]),
    "The hour has rentals": pl.col("rentals") > 0,
}
# A few bad rows are normal. With more, something happened to the whole file
MOST_BAD_ROWS = 0.01


def read_hours(path: Path = UCI_FILE) -> pl.DataFrame:
    """Read the hours, undo the normalization and add the inputs of the models."""
    content = path.read_bytes()
    if hashlib.sha256(content).hexdigest() != UCI_SHA256:
        raise ValueError(f"{path.name} isn't the file that UCI published")

    with zipfile.ZipFile(path) as zipped:
        raw = pl.read_csv(zipped.read("hour.csv"), try_parse_dates=True)

    hours = raw.select(
        starts_at=pl.col("dteday").cast(pl.Datetime("us")) + pl.duration(hours="hr"),
        weather_code=pl.col("weathersit").clip(upper_bound=3),
        # The Readme of the zip says t / 41, and the page of UCI says (t + 8) / 47. The page is
        # right: its mean difference with the thermometer of the airport is 0.9 °C, against 4.5
        temperature_c=pl.col("temp") * 47 - 8,
        humidity_percent=pl.col("hum") * 100,
        wind_kmh=pl.col("windspeed") * 67,
        rentals="cnt",
    )
    return hour_features(hours).with_columns(atemp=raw["atemp"])


def check(hours: pl.DataFrame) -> dict[str, int]:
    """Count the rows that break each rule."""
    broken = hours.select((~rule).sum().alias(name) for name, rule in RULES.items())
    return broken.row(0, named=True)


def good_hours(hours: pl.DataFrame) -> pl.DataFrame:
    """Keep the rows that follow all the rules, or stop if too many rows break them."""
    good = hours.filter(*RULES.values())
    if good.height < hours.height * (1 - MOST_BAD_ROWS):
        raise ValueError(f"Too many rows break the rules: {check(hours)}")
    return good
