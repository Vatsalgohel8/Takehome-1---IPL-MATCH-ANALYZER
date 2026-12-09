"""report.py - turns analysis results into text, and saves the report file."""

import os
from datetime import datetime

import pandas as pd

import data_loader


def _title(text):
    return f"{text}\n{'-' * len(text)}"


# ------------------------------------------------------------ formatters
def format_overview(info, log, analyzer):
    facts = analyzer.dataset_facts()
    name_width = max(len(name) for name, _, _ in info["table"])
    lines = [
        _title("Dataset overview"),
        f"Rows    : {info['rows']}",
        f"Columns : {info['columns']}",
        "",
        "Raw data (before cleaning):",
        f"{'Column':<{name_width}}  {'Data type':<14}  Missing",
    ]
    for name, dtype, missing in info["table"]:
        lines.append(f"{name:<{name_width}}  {dtype:<14}  {missing:>7}")

    lines += ["", "Cleaning steps:"]
    lines += [f"  - {message}" for message in log]

    remaining = analyzer.missing_after_cleaning()
    lines += ["", "Missing values left after cleaning:"]
    if remaining:
        lines += [f"  {name}: {n}" for name, n in remaining]
    else:
        lines.append("  none")

    lines += [
        "",
        f"Matches in cleaned data : {facts['matches']}",
        f"Seasons covered         : {facts['first_season']} to {facts['last_season']} "
        f"({facts['seasons']} seasons)",
        f"Teams / venues          : {facts['teams']} / {facts['venues']}",
        f"Matches with no winner  : {facts['no_result']}",
    ]
    return "\n".join(lines)


def format_team_performance(rows):
    if not rows:
        return "No matches with a winner found."
    width = max(len("Team"), max(len(row[0]) for row in rows))
    lines = [
        _title("Team performance"),
        f"{'Team':<{width}}  {'Played':>6}  {'Won':>4}  {'Win %':>6}",
    ]
    for team, played, won, pct in rows:
        lines.append(f"{team:<{width}}  {played:>6}  {won:>4}  {pct:>6.2f}")
    lines.append("")
    lines.append("Only matches that produced a winner are counted.")
    return "\n".join(lines)


def format_toss(summary):
    if summary["total"] == 0:
        return _title("Toss analysis") + "\nNo matches with a winner found."
    lines = [
        _title("Toss analysis"),
        f"Matches with a winner       : {summary['total']}",
        f"Toss winner won the match   : {summary['won']}",
        f"Toss winner lost the match  : {summary['lost']}",
        f"Toss winner win percentage  : {summary['pct']:.2f}%",
        "",
        "By the toss winner's decision:",
    ]
    names = {"bat": "Chose to bat first  ", "field": "Chose to field first"}
    for decision, (n, n_won, pct) in summary["by_decision"].items():
        lines.append(f"  {names[decision]}: {n_won} wins in {n} matches ({pct:.2f}%)")

    z = summary["z_score"]
    lines.append("")
    if summary["significant"]:
        lines.append(
            f"Conclusion: the toss winner's win rate differs from 50% by more than "
            f"chance alone would usually explain (z = {z:.2f})."
        )
    else:
        lines.append(
            f"Conclusion: the toss winner's win rate is close enough to 50% to be "
            f"explained by chance (z = {z:.2f}). The data shows no clear advantage "
            f"from winning the toss."
        )
    return "\n".join(lines)


def format_venue(summary):
    lines = [_title(f"Venue analysis: {summary['venue']}")]
    if summary["total"] == 0:
        lines.append("No completed matches with a winner at this venue.")
        return "\n".join(lines)
    lines += [
        f"Matches with a winner  : {summary['total']}",
        f"Won batting first      : {summary['bat_first']} ({summary['bat_pct']:.2f}%)",
        f"Won fielding first     : {summary['field_first']} ({summary['field_pct']:.2f}%)",
    ]
    return "\n".join(lines)


def format_venue_table(rows):
    if not rows:
        return "No venue has enough matches to summarise."
    width = max(len("Venue"), max(len(row[0]) for row in rows))
    lines = [
        f"{'Venue':<{width}}  {'Matches':>7}  {'Bat 1st won':>11}  {'Field 1st won':>13}  {'Bat 1st %':>9}"
    ]
    for venue, total, bat, field in rows:
        pct = bat / total * 100 if total else 0.0
        lines.append(f"{venue:<{width}}  {total:>7}  {bat:>11}  {field:>13}  {pct:>9.2f}")
    return "\n".join(lines)


def format_top_players(rows):
    if not rows:
        return "No Player of the Match data found."
    width = max(len("Player"), max(len(row[0]) for row in rows))
    lines = [
        _title("Top 10 Player of the Match winners"),
        f"{'Rank':<4}  {'Player':<{width}}  Awards",
    ]
    for rank, (player, count) in enumerate(rows, start=1):
        lines.append(f"{rank:<4}  {player:<{width}}  {count:>6}")
    return "\n".join(lines)


def format_head_to_head(result):
    a, b = result["team_a"], result["team_b"]
    label_width = max(len("Matches played"), len(f"{a} won"), len(f"{b} won"), len("No result"))
    lines = [
        _title(f"Head-to-head: {a} vs {b}"),
        f"{'Matches played':<{label_width}} : {result['played']}",
        f"{a + ' won':<{label_width}} : {result['a_won']}",
        f"{b + ' won':<{label_width}} : {result['b_won']}",
        f"{'No result':<{label_width}} : {result['no_result']}",
    ]
    return "\n".join(lines)


def format_season_table(per_season):
    lines = [f"{'Season':<8} Matches"]
    lines += [f"{season:<8} {count:>7}" for season, count in per_season.items()]
    return "\n".join(lines)


# ------------------------------------------------------------ the report
def build_report(analyzer, info, log):
    """Return the whole summary as one text string."""
    parts = [
        "IPL MATCH ANALYZER - SUMMARY REPORT",
        f"Generated on {datetime.now():%Y-%m-%d %H:%M}",
        "=" * 40,
        format_overview(info, log, analyzer),
        format_team_performance(analyzer.team_performance()),
        format_toss(analyzer.toss_summary()),
        _title("Batting first vs fielding first (venues with 10+ matches)")
        + "\n"
        + format_venue_table(analyzer.all_venue_summaries(min_matches=10)),
        format_top_players(analyzer.top_players(10)),
        _title("Matches played in each season")
        + "\n"
        + format_season_table(analyzer.matches_per_season()),
    ]
    return "\n\n".join(parts) + "\n"


def save_report(file_name, analyzer, info, log):
    """Write the report to a .txt file, or the team table to a .csv file.

    Returns the file name actually used. Raises ValueError for a bad name and
    OSError if the file cannot be written.
    """
    file_name = file_name.strip().strip("\"'")
    if not file_name:
        raise ValueError("The file name cannot be empty.")
    extension = os.path.splitext(file_name)[1].lower()
    if extension == "":
        file_name += ".txt"
        extension = ".txt"
    if extension not in (".txt", ".csv"):
        raise ValueError("Please use a .txt or .csv file name.")

    if extension == ".csv":
        table = pd.DataFrame(
            analyzer.team_performance(),
            columns=["Team", "Matches_Played", "Matches_Won", "Win_Percentage"],
        )
        table.to_csv(file_name, index=False)
    else:
        with open(file_name, "w", encoding="utf-8") as handle:
            handle.write(build_report(analyzer, info, log))
    return file_name
