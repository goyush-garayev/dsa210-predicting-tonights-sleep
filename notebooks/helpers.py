"""Small helpers shared by all notebooks: colours, paths and file loading."""
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

# Colours from the visualization recitation (one meaning per colour)
INK = "#17324D"
BLUE = "#0072B2"      # deep sleep / the main thing we measure
RED = "#D55E00"       # late exercise / warnings
PURPLE = "#7B61A8"    # heart signals
GREEN = "#009E73"
GRAY = "#8A97A5"      # baselines / context
LIGHT = "#E8EEF3"

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"              # private, ignored by git
PROCESSED = ROOT / "data" / "processed"  # private, ignored by git
FIGURES = ROOT / "figures"
PROCESSED.mkdir(parents=True, exist_ok=True)
FIGURES.mkdir(exist_ok=True)

# The study window: 90 days, starting at the first complete day
START = pd.Timestamp("2026-08-19")
END = pd.Timestamp("2026-11-16")
DAY_START_HOUR = 5     # a "day" runs from 05:00 to 05:00 because I go to bed after midnight
CUTOFF_HOUR = 21       # prediction features only use data before 21:00


def set_style():
    sns.set_theme(style="whitegrid")
    plt.rcParams.update({
        "font.family": ["Segoe UI", "DejaVu Sans"],
        "axes.edgecolor": GRAY, "axes.labelcolor": INK, "text.color": INK,
        "xtick.color": INK, "ytick.color": INK, "grid.color": LIGHT,
        "axes.titleweight": "bold", "axes.titlelocation": "left", "axes.titlesize": 13,
        "axes.spines.top": False, "axes.spines.right": False,
    })


def save(fig, name):
    fig.savefig(FIGURES / name, dpi=160, bbox_inches="tight", facecolor="white")


def load_stream(folder):
    """Read every CSV of one metric into one table, with a UTC time column."""
    files = sorted((RAW / folder).glob("*.csv"))
    df = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)
    df["time"] = pd.to_datetime(df["timestamp"], utc=True, format="ISO8601").dt.tz_localize(None)
    return df.drop(columns=["timestamp", "data source"])


def load_daily(folder):
    """Read a one-value-per-day file. The date is the morning the sleep ended."""
    df = load_stream(folder)
    df["date"] = df["time"].dt.normalize()
    return df.drop(columns="time").set_index("date")


def load_sleep():
    """Read sleep sessions and add minutes per stage and local start/end times."""
    sleep = pd.read_csv(next((RAW / "Sleep").glob("UserSleeps_*.csv")))
    stages = pd.read_csv(next((RAW / "Sleep").glob("UserSleepStages_*.csv")))

    def to_time(col):
        return pd.to_datetime(col, utc=True, format="ISO8601").dt.tz_localize(None)

    stages["minutes"] = (to_time(stages["sleep_stage_end"])
                         - to_time(stages["sleep_stage_start"])).dt.total_seconds() / 60
    per_stage = stages.pivot_table(index="sleep_id", columns="sleep_stage_type",
                                   values="minutes", aggfunc="sum")
    sleep = sleep.merge(per_stage, left_on="sleep_id", right_index=True, how="left")

    # "+04:00" -> 4 hours
    sleep["offset"] = pd.to_timedelta(sleep["start_utc_offset"].str.replace("+", "") + ":00")
    sleep["start_utc"] = to_time(sleep["sleep_start"])
    sleep["end_utc"] = to_time(sleep["sleep_end"])
    sleep["start"] = sleep["start_utc"] + sleep["offset"]
    sleep["end"] = sleep["end_utc"] + sleep["offset"]
    sleep["version"] = sleep["algorithm_version"].str[-2:]
    # A bedtime before noon belongs to the evening before
    sleep["night"] = (sleep["start"] - pd.Timedelta(hours=12)).dt.normalize()
    return sleep
