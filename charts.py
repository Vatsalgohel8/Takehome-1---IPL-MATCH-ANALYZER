"""charts.py - the three required Matplotlib charts.

Each function saves a PNG in the charts folder, shows it in a window when a
display is available, and returns the path of the saved file.
"""

import os

import matplotlib
import matplotlib.pyplot as plt

CHART_DIR = "charts"

BLUE = "#2a6f97"
ORANGE = "#e76f51"

# Backends that cannot open a window.
_NON_INTERACTIVE = {"agg", "cairo", "pdf", "pgf", "ps", "svg", "template"}


def _finish(fig, filename, chart_dir, show):
    os.makedirs(chart_dir, exist_ok=True)
    path = os.path.join(chart_dir, filename)
    fig.savefig(path, dpi=150)
    if show and matplotlib.get_backend().lower() not in _NON_INTERACTIVE:
        plt.show()
    plt.close(fig)
    return path


def wins_bar_chart(analyzer, chart_dir=CHART_DIR, show=True):
    """Bar chart: matches won by each team."""
    rows = analyzer.wins_by_team()
    if not rows:
        raise ValueError("There are no matches with a winner to chart.")
    teams = [team for team, _ in rows]
    wins = [won for _, won in rows]

    fig, ax = plt.subplots(figsize=(11, 6), layout="constrained")
    bars = ax.bar(teams, wins, color=BLUE)
    ax.bar_label(bars, padding=3)
    ax.set_title("Matches Won by Each IPL Team")
    ax.set_xlabel("Team")
    ax.set_ylabel("Matches won")
    ax.tick_params(axis="x", rotation=45)
    for label in ax.get_xticklabels():
        label.set_ha("right")
    ax.spines[["top", "right"]].set_visible(False)
    return _finish(fig, "wins_by_team.png", chart_dir, show)


def toss_pie_chart(analyzer, chart_dir=CHART_DIR, show=True):
    """Pie chart: did the toss winner win or lose the match?"""
    summary = analyzer.toss_summary()
    if summary["total"] == 0:
        raise ValueError("There are no matches with a winner to chart.")

    fig, ax = plt.subplots(figsize=(7, 7), layout="constrained")
    ax.pie(
        [summary["won"], summary["lost"]],
        labels=[
            f"Toss winner won\n({summary['won']} matches)",
            f"Toss winner lost\n({summary['lost']} matches)",
        ],
        colors=[BLUE, ORANGE],
        autopct="%1.1f%%",
        startangle=90,
        counterclock=False,
        wedgeprops={"edgecolor": "white", "linewidth": 2},
        textprops={"fontsize": 12},
    )
    ax.set_title("Did the Toss Winner Win the Match?")
    ax.axis("equal")
    return _finish(fig, "toss_result.png", chart_dir, show)


def season_line_chart(analyzer, chart_dir=CHART_DIR, show=True):
    """Line chart: matches played in each season."""
    per_season = analyzer.matches_per_season()
    if not per_season:
        raise ValueError("There is no season information to chart.")
    seasons = list(per_season)
    counts = list(per_season.values())

    fig, ax = plt.subplots(figsize=(11, 6), layout="constrained")
    ax.plot(seasons, counts, marker="o", color=BLUE, linewidth=2)
    for season, count in zip(seasons, counts):
        ax.annotate(str(count), (season, count), textcoords="offset points",
                    xytext=(0, 8), ha="center", fontsize=9)
    ax.set_title("Matches Played in Each IPL Season")
    ax.set_xlabel("Season")
    ax.set_ylabel("Matches played")
    ax.set_xticks(seasons)
    ax.tick_params(axis="x", rotation=45)
    ax.set_ylim(0, max(counts) * 1.15)
    ax.grid(axis="y", alpha=0.3)
    ax.spines[["top", "right"]].set_visible(False)
    return _finish(fig, "matches_per_season.png", chart_dir, show)
