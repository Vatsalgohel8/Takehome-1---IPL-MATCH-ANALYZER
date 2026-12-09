"""data_loader.py - load, inspect and clean the IPL matches dataset.

Works with the columns of matches.csv from the Kaggle "IPL Complete Dataset"
(both the 2008-2019 version and the newer versions up to 2024/25).
"""

import os
import re

import numpy as np
import pandas as pd

# Columns the program cannot work without ("season" or "date" is also needed).
REQUIRED_COLUMNS = (
    "team1",
    "team2",
    "toss_winner",
    "toss_decision",
    "winner",
    "venue",
    "player_of_match",
)

TEAM_COLUMNS = ("team1", "team2", "toss_winner", "winner")
TEXT_COLUMNS = TEAM_COLUMNS + ("toss_decision", "venue", "city", "player_of_match")

# Text that really means "nothing here" (compared in lower case).
MISSING_TOKENS = {"", "na", "n/a", "nan", "none", "null", "no result", "abandoned"}

NO_AWARD = "No award"

# Renamed franchises and spelling variants -> one consistent name.
# Keys are lower case.
TEAM_NAME_MAP = {
    "delhi daredevils": "Delhi Capitals",
    "kings xi punjab": "Punjab Kings",
    "royal challengers bangalore": "Royal Challengers Bengaluru",
    "rising pune supergiants": "Rising Pune Supergiant",
    "pune warriors": "Pune Warriors India",
}

# Same ground under different names / spellings. Keys are lower case with
# dots removed, the city after the comma already stripped.
VENUE_NAME_MAP = {
    "m chinnaswamy stadium": "M Chinnaswamy Stadium",
    "feroz shah kotla": "Arun Jaitley Stadium",
    "feroz shah kotla ground": "Arun Jaitley Stadium",
    "punjab cricket association stadium": "Punjab Cricket Association IS Bindra Stadium",
    "punjab cricket association is bindra stadium": "Punjab Cricket Association IS Bindra Stadium",
    "rajiv gandhi international stadium": "Rajiv Gandhi International Stadium",
    "rajiv gandhi intl cricket stadium": "Rajiv Gandhi International Stadium",
    "ma chidambaram stadium": "MA Chidambaram Stadium",
    "m a chidambaram stadium": "MA Chidambaram Stadium",
    "sardar patel stadium": "Narendra Modi Stadium",
    "subrata roy sahara stadium": "Maharashtra Cricket Association Stadium",
    "sheikh zayed stadium": "Sheikh Zayed Stadium",
    "zayed cricket stadium": "Sheikh Zayed Stadium",
}

DECISION_MAP = {
    "bat": "bat",
    "batting": "bat",
    "field": "field",
    "fielding": "field",
    "bowl": "field",
    "bowling": "field",
}


# ---------------------------------------------------------------- loading
def load_matches(path):
    """Read the CSV file and return the raw DataFrame.

    Raises FileNotFoundError if the file is missing and ValueError if the
    file is empty, unreadable or does not look like matches.csv.
    """
    if not os.path.isfile(path):
        raise FileNotFoundError(f"File not found: {path}")
    try:
        df = pd.read_csv(path)
    except pd.errors.EmptyDataError:
        raise ValueError("The file is empty.") from None
    except pd.errors.ParserError as exc:
        raise ValueError(f"The file could not be read as CSV ({exc}).") from None
    except UnicodeDecodeError:
        raise ValueError("The file is not a text/CSV file.") from None

    df.columns = [str(col).strip().lower() for col in df.columns]

    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if "season" not in df.columns and "date" not in df.columns:
        missing.append("season (or date)")
    if missing:
        raise ValueError(
            "This does not look like matches.csv. Missing column(s): "
            + ", ".join(missing)
        )
    return df


def inspect_dataset(df):
    """Return rows, column count and a (column, dtype, missing) tuple per column."""
    table = [
        (str(col), str(df[col].dtype), int(df[col].isna().sum()))
        for col in df.columns
    ]
    return {"rows": len(df), "columns": len(df.columns), "table": table}


# --------------------------------------------------------------- cleaning
def normalise_team(name):
    """Return the consistent spelling of a team name."""
    if not isinstance(name, str):
        return name
    text = re.sub(r"\s+", " ", name).strip()
    mapped = TEAM_NAME_MAP.get(text.lower())
    if mapped:
        return mapped
    if text.islower() or text.isupper():
        text = text.title()
    return text


def normalise_venue(name):
    """Return the consistent spelling of a venue name (city suffix removed)."""
    if not isinstance(name, str):
        return name
    text = name.split(",")[0]
    text = re.sub(r"\s+", " ", text.replace(".", " ")).strip()
    return VENUE_NAME_MAP.get(text.lower(), text)


def _clean_text(series):
    """Trim spaces and turn 'NA', 'none', blanks ... into real missing values."""

    def fix(value):
        if pd.isna(value):
            return np.nan
        text = re.sub(r"\s+", " ", str(value)).strip()
        return np.nan if text.lower() in MISSING_TOKENS else text

    return series.map(fix)


def _season_year(season_value, match_date):
    """One 4-digit year per match; the match date is the most reliable source."""
    if pd.notna(match_date):
        return int(match_date.year)
    text = str(season_value)
    split = re.match(r"(\d{4})\s*[/-]\s*(\d{2,4})", text)
    if split:
        end = split.group(2)
        return int(split.group(1)[:2] + end) if len(end) == 2 else int(end)
    single = re.match(r"(\d{4})", text)
    return int(single.group(1)) if single else np.nan


def _distinct(df, columns):
    values = set()
    for col in columns:
        if col in df.columns:
            values.update(df[col].dropna().unique())
    return len(values)


def clean_matches(raw):
    """Return (clean DataFrame, list of messages describing what was done)."""
    df = raw.copy()
    log = []

    # 1. duplicates
    before = len(df)
    df = df.drop_duplicates(subset="id") if "id" in df.columns else df.drop_duplicates()
    if len(df) < before:
        log.append(f"Removed {before - len(df)} duplicate row(s).")

    # 2. blanks / stray spaces in text columns
    for col in TEXT_COLUMNS:
        if col in df.columns:
            df[col] = _clean_text(df[col])

    # 3. team names
    teams_before = _distinct(df, TEAM_COLUMNS)
    for col in TEAM_COLUMNS:
        df[col] = df[col].map(normalise_team)
    teams_after = _distinct(df, TEAM_COLUMNS)
    log.append(
        f"Team names made consistent: {teams_before} spellings -> {teams_after} teams "
        "(e.g. Delhi Daredevils = Delhi Capitals)."
    )

    # 4. venue names
    venues_before = _distinct(df, ("venue",))
    df["venue"] = df["venue"].map(normalise_venue)
    venues_after = _distinct(df, ("venue",))
    log.append(
        f"Venue names made consistent: {venues_before} spellings -> {venues_after} venues."
    )

    # 5. seasons
    if "date" in df.columns:
        dates = pd.to_datetime(df["date"], errors="coerce")
    else:
        dates = pd.Series(pd.NaT, index=df.index)
    raw_seasons = df["season"] if "season" in df.columns else pd.Series(np.nan, index=df.index)
    labels_before = raw_seasons.nunique(dropna=True)
    df["season"] = pd.array(
        [_season_year(s, d) for s, d in zip(raw_seasons, dates)], dtype="Int64"
    )
    log.append(
        f"Season values converted to one 4-digit year: {labels_before} labels -> "
        f"{df['season'].nunique()} seasons (taken from the match date)."
    )

    # 6. toss decision spelling
    df["toss_decision"] = df["toss_decision"].str.lower().map(
        lambda v: DECISION_MAP.get(v, np.nan) if isinstance(v, str) else np.nan
    )

    # 7. rows we cannot use at all
    unusable = df["team1"].isna() | df["team2"].isna()
    if unusable.any():
        df = df[~unusable]
        log.append(f"Dropped {int(unusable.sum())} row(s) with a missing team name.")

    # 8. missing values we can sensibly fill
    if "city" in df.columns:
        n = int(df["city"].isna().sum())
        if n:
            df["city"] = df["city"].fillna("Unknown")
            log.append(f"Filled {n} missing city value(s) with 'Unknown'.")
    n = int(df["player_of_match"].isna().sum())
    if n:
        df["player_of_match"] = df["player_of_match"].fillna(NO_AWARD)
        log.append(f"Filled {n} missing player_of_match value(s) with '{NO_AWARD}'.")

    # 9. matches without a winner are kept but excluded from win percentages
    n = int(df["winner"].isna().sum())
    log.append(
        f"{n} match(es) have no winner (no result / abandoned): kept in the data, "
        "excluded from win percentages."
    )

    # 10. helper column: who batted first
    team1 = df["team1"].to_numpy(dtype=object)
    team2 = df["team2"].to_numpy(dtype=object)
    toss = df["toss_winner"].to_numpy(dtype=object)
    decision = df["toss_decision"].to_numpy(dtype=object)
    other = np.where(toss == team1, team2, team1)
    first = np.where(decision == "bat", toss, other)
    valid = ((toss == team1) | (toss == team2)) & df["toss_decision"].isin(["bat", "field"]).to_numpy()
    df["batting_first"] = np.where(valid, first, np.nan)

    return df.reset_index(drop=True), log
