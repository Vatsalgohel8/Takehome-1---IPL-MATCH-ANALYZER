"""analyzer.py - the IPLAnalyzer class: every calculation on the cleaned data."""

import numpy as np
import pandas as pd

import data_loader

# Short names users may type.
ABBREVIATIONS = {
    "mi": "Mumbai Indians",
    "csk": "Chennai Super Kings",
    "rcb": "Royal Challengers Bengaluru",
    "kkr": "Kolkata Knight Riders",
    "srh": "Sunrisers Hyderabad",
    "dc": "Delhi Capitals",
    "pbks": "Punjab Kings",
    "kxip": "Punjab Kings",
    "rr": "Rajasthan Royals",
    "gt": "Gujarat Titans",
    "lsg": "Lucknow Super Giants",
    "rps": "Rising Pune Supergiant",
}


def _percent(part, whole):
    return float(part) / whole * 100 if whole else 0.0


class IPLAnalyzer:
    """Answers questions about teams, toss, venues and players.

    Methods return plain Python data (tuples, lists, dicts) so that the menu,
    the charts and the report can all reuse them.
    """

    def __init__(self, matches):
        self.matches = matches.reset_index(drop=True)
        # Matches with no winner never count towards win percentages.
        self.decided = self.matches[self.matches["winner"].notna()]
        self._teams = sorted(
            set(self.matches["team1"].dropna()) | set(self.matches["team2"].dropna())
        )
        self._team_lookup = {team.lower(): team for team in self._teams}

    # ---------------------------------------------------------- basics
    def team_names(self):
        return list(self._teams)

    def resolve_team(self, text):
        """Turn what the user typed into an exact team name, or None."""
        name = data_loader.normalise_team(text)
        if not isinstance(name, str) or not name:
            return None
        key = name.lower()
        if key in self._team_lookup:
            return self._team_lookup[key]
        abbreviation = ABBREVIATIONS.get(key)
        if abbreviation in self._teams:
            return abbreviation
        if len(key) >= 3:
            hits = [team for team in self._teams if key in team.lower()]
            if len(hits) == 1:
                return hits[0]
        return None

    def dataset_facts(self):
        seasons = self.matches["season"].dropna()
        return {
            "matches": len(self.matches),
            "no_result": len(self.matches) - len(self.decided),
            "first_season": int(seasons.min()) if len(seasons) else None,
            "last_season": int(seasons.max()) if len(seasons) else None,
            "seasons": int(seasons.nunique()),
            "teams": len(self._teams),
            "venues": len(self.venue_names()),
        }

    def missing_after_cleaning(self):
        counts = self.matches.isna().sum()
        # batting_first is a helper column added by the cleaning step.
        return [
            (str(col), int(n))
            for col, n in counts.items()
            if n > 0 and col != "batting_first"
        ]

    # ----------------------------------------------------------- teams
    def team_performance(self):
        """List of (team, played, won, win %) sorted by win % (best first).

        'Played' counts only matches that produced a winner.
        """
        data = self.decided
        played = pd.concat([data["team1"], data["team2"]]).value_counts()
        wins = data["winner"].value_counts()
        rows = []
        for team, n_played in played.items():
            n_won = int(wins.get(team, 0))
            rows.append((team, int(n_played), n_won, round(_percent(n_won, n_played), 2)))
        rows.sort(key=lambda row: (-row[3], -row[1], row[0]))
        return rows

    def wins_by_team(self):
        """List of (team, wins) sorted by wins (most first) - used by the bar chart."""
        rows = [(team, won) for team, _, won, _ in self.team_performance()]
        rows.sort(key=lambda row: (-row[1], row[0]))
        return rows

    def head_to_head(self, team_a, team_b):
        m = self.matches
        mask = ((m["team1"] == team_a) & (m["team2"] == team_b)) | (
            (m["team1"] == team_b) & (m["team2"] == team_a)
        )
        games = m[mask]
        a_won = int((games["winner"] == team_a).sum())
        b_won = int((games["winner"] == team_b).sum())
        return {
            "team_a": team_a,
            "team_b": team_b,
            "played": len(games),
            "a_won": a_won,
            "b_won": b_won,
            "no_result": len(games) - a_won - b_won,
        }

    # ------------------------------------------------------------ toss
    def toss_summary(self):
        """How often did the toss winner win the match?"""
        data = self.decided.dropna(subset=["toss_winner"])
        total = len(data)
        won = int((data["toss_winner"] == data["winner"]).sum())

        by_decision = {}
        for decision in ("bat", "field"):
            subset = data[data["toss_decision"] == decision]
            n = len(subset)
            n_won = int((subset["toss_winner"] == subset["winner"]).sum())
            by_decision[decision] = (n, n_won, _percent(n_won, n))

        # Is the result different from a coin flip (50%)? Simple z-test.
        z_score = 0.0
        if total:
            z_score = float((won / total - 0.5) / np.sqrt(0.25 / total))

        return {
            "total": total,
            "won": won,
            "lost": total - won,
            "pct": _percent(won, total),
            "by_decision": by_decision,
            "z_score": z_score,
            "significant": abs(z_score) >= 1.96,
        }

    # ---------------------------------------------------------- venues
    def venue_names(self):
        return sorted(self.matches["venue"].dropna().unique())

    def find_venues(self, query):
        """Venues whose name equals (or, failing that, contains) the query."""
        name = data_loader.normalise_venue(query)
        if not isinstance(name, str) or not name:
            return []
        key = name.lower()
        venues = self.venue_names()
        exact = [v for v in venues if v.lower() == key]
        if exact:
            return exact
        return [v for v in venues if key in v.lower()]

    def venue_summary(self, venue):
        """Batting first vs fielding first results at one venue."""
        data = self.decided[
            (self.decided["venue"] == venue) & self.decided["batting_first"].notna()
        ]
        total = len(data)
        bat_first = int((data["winner"] == data["batting_first"]).sum())
        field_first = total - bat_first
        return {
            "venue": venue,
            "all_matches": int((self.matches["venue"] == venue).sum()),
            "total": total,
            "bat_first": bat_first,
            "field_first": field_first,
            "bat_pct": _percent(bat_first, total),
            "field_pct": _percent(field_first, total),
        }

    def all_venue_summaries(self, min_matches=10):
        """List of (venue, matches with a winner, bat-first wins, field-first wins)."""
        rows = []
        for venue in self.venue_names():
            s = self.venue_summary(venue)
            if s["total"] >= min_matches:
                rows.append((venue, s["total"], s["bat_first"], s["field_first"]))
        rows.sort(key=lambda row: (-row[1], row[0]))
        return rows

    # --------------------------------------------------------- players
    def top_players(self, n=10):
        """List of (player, awards) for the n most frequent Player of the Match."""
        awards = self.matches["player_of_match"].dropna()
        awards = awards[awards != data_loader.NO_AWARD]
        counts = awards.value_counts()
        rows = [(str(player), int(count)) for player, count in counts.items()]
        rows.sort(key=lambda row: (-row[1], row[0]))
        return rows[:n]

    # --------------------------------------------------------- seasons
    def matches_per_season(self):
        """Dictionary {season: matches played}, in season order (all matches)."""
        counts = self.matches.dropna(subset=["season"]).groupby("season").size()
        return {int(season): int(n) for season, n in counts.sort_index().items()}
