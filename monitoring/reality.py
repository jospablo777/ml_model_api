"""What happened after the data of UCI: the public trips and the weather of the airport.

python -m monitoring.reality 2013   from that year to the last month that exists

It downloads 1.6 GB for those years, and keeps a table with one row for each hour. The license of
the trips lets us analyze them, and it doesn't let us publish them as our own data set
(https://capitalbikeshare.com/data-license-agreement). So the table stays in this computer, and
the repo only has our metrics.
"""

import argparse
import io
import re
import zipfile
from pathlib import Path
from urllib.request import urlopen

import polars as pl

DOWNLOADS = Path(__file__).with_name("downloads")
HOURS_FILE = DOWNLOADS / "hours.parquet"

TRIPS = "https://s3.amazonaws.com/capitalbikeshare-data/"
# The reports of Reagan National Airport (NOAA, Global Historical Climatology Network hourly)
WEATHER = (
    "https://www.ncei.noaa.gov/oa/global-historical-climatology-network/hourly/access/"
    "by-year/{year}/psv/GHCNh_USW00013743_{year}.psv"
)
# Rain, snow, drizzle, ice, hail and thunder, in the codes of the reports
WET = "RA|SN|DZ|PL|TS|GS|GR|IC|UP|SG"
# Mist, fog and haze
MIST = "BR|FG|HZ"
PRESENT_WEATHER = [f"pres_wx_{kind}{i}" for kind in ("AU", "AW", "MW") for i in (1, 2, 3)]


def download(url: str) -> bytes:
    with urlopen(url, timeout=120) as response:
        return response.read()


def trip_files(since: int) -> list[str]:
    """One file for each year until 2017, and one for each month since 2018."""
    listing = download(TRIPS).decode()
    names = re.findall(r"<Key>(\d+-capitalbikeshare-tripdata\.zip)</Key>", listing)
    return sorted(name for name in names if int(name[:4]) >= since)


def count_trips(zipped: bytes) -> pl.DataFrame:
    """Count the trips that began in each hour."""
    tables = []
    with zipfile.ZipFile(io.BytesIO(zipped)) as files:
        for name in files.namelist():
            # Some files have a hidden copy of each name, made by macOS
            if name.startswith("__MACOSX") or not name.endswith(".csv"):
                continue
            trips = pl.read_csv(files.read(name), infer_schema=False)
            # The columns changed their names in 2020
            start = "started_at" if "started_at" in trips.columns else "Start date"
            hour = pl.col(start).str.replace("T", " ").str.slice(0, 13) + ":00"
            tables.append(
                trips.group_by(starts_at=hour.str.to_datetime("%Y-%m-%d %H:%M")).agg(
                    rentals=pl.len().cast(pl.Int64)
                )
            )
    return pl.concat(tables)


def read_weather(reports: bytes) -> pl.DataFrame:
    """The weather of each hour, in the units and the codes of our model."""
    table = pl.read_csv(reports, separator="|", infer_schema=False)
    present = pl.concat_str(pl.col(PRESENT_WEATHER).fill_null(""), separator=" ")
    # 08 and 09 are a covered sky
    covered = pl.col("sky_condition").str.slice(0, 2).is_in(["08", "09"])
    utc = pl.col("DATE").str.to_datetime().dt.replace_time_zone("UTC")
    hour = utc.dt.convert_time_zone("America/New_York").dt.replace_time_zone(None)

    return (
        table.group_by(starts_at=hour.dt.truncate("1h"))
        .agg(
            temperature_c=pl.col("temperature").cast(pl.Float64).mean(),
            humidity_percent=pl.col("relative_humidity").cast(pl.Float64).mean(),
            # NOAA has m/s
            wind_kmh=pl.col("wind_speed").cast(pl.Float64).mean() * 3.6,
            wet=present.str.contains(WET).any(),
            grey=(covered.drop_nulls().last() | present.str.contains(MIST).any()),
        )
        .select(
            "starts_at", "temperature_c", "humidity_percent", "wind_kmh",
            # This rule gives the code of UCI in 9 of each 10 hours of 2011 and 2012
            weather_code=pl.when("wet").then(3).when("grey").then(2).otherwise(1),
        )
    )  # fmt: skip


def build(since: int) -> pl.DataFrame:
    """Download what is missing, and join the trips and the weather of each hour."""
    DOWNLOADS.mkdir(exist_ok=True)
    files = trip_files(since)
    trips = []
    for name in files:
        # We keep the count of each file, so the next month only downloads the new one
        count = DOWNLOADS / f"{name}.parquet"
        if not count.exists():
            print(f"Downloading {name}")
            count_trips(download(TRIPS + name)).write_parquet(count)
        trips.append(pl.read_parquet(count))

    # A trip can begin in the last minutes of a month and be in the file of the next one
    rentals = pl.concat(trips).group_by("starts_at").agg(pl.col("rentals").sum())
    years = range(since, int(files[-1][:4]) + 1)
    weather = pl.concat(read_weather(download(WEATHER.format(year=year))) for year in years)

    # An hour without trips doesn't appear in the files, and it happened too
    hours = pl.DataFrame(
        {"starts_at": pl.datetime_range(*rentals["starts_at"].sort()[[0, -1]], "1h", eager=True)}
    )
    hours = (
        hours.filter(pl.col("starts_at").dt.year() >= since)
        .join(rentals, on="starts_at", how="left")
        .with_columns(pl.col("rentals").fill_null(0))
        .join(weather, on="starts_at", how="left")
        .sort("starts_at")
    )
    complete = hours.drop_nulls()
    print(f"{complete.height:,} hours, and {hours.height - complete.height} without weather")
    complete.write_parquet(HOURS_FILE)
    return complete


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Download what happened in each hour")
    parser.add_argument("since", type=int, help="first year, like 2013")
    build(parser.parse_args().since)
