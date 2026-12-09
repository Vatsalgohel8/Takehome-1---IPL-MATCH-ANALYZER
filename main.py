"""main.py - menu-driven IPL Match Analyzer.

Run:  python main.py                (looks for data/matches.csv, then matches.csv)
      python main.py path/to/matches.csv
"""

import os
import sys

import charts
import data_loader
import report
from analyzer import IPLAnalyzer

DEFAULT_PATHS = [os.path.join("data", "matches.csv"), "matches.csv"]

MENU = """
===== IPL MATCH ANALYZER =====
1. Dataset overview
2. Team performance
3. Toss analysis
4. Venue analysis
5. Top Player of the Match winners
6. Head-to-head record
7. Show charts
8. Save report
9. Exit"""

CHART_MENU = """
Charts:
1. Wins by each team (bar chart)
2. Toss winner won / lost (pie chart)
3. Matches played in each season (line chart)
4. All charts
5. Back to main menu"""

CHART_FUNCTIONS = {
    1: charts.wins_bar_chart,
    2: charts.toss_pie_chart,
    3: charts.season_line_chart,
}


# ------------------------------------------------------------------ input
def read_menu_choice():
    """Return the chosen number, or None (after a message) for bad input."""
    text = input("Enter your choice: ").strip()
    try:
        choice = int(text)
    except ValueError:
        choice = None
    if choice is None or not 0 <= choice <= 9:
        print("Invalid input. Please enter a number from 1 to 9.")
        return None
    return choice


def ask_team(analyzer, prompt, not_allowed=None):
    """Keep asking until a valid team is entered. Returns None if the user types 'back'."""
    while True:
        text = input(prompt).strip()
        if text.lower() == "back":
            return None
        team = analyzer.resolve_team(text)
        if team is None:
            print("Team not found. Please try again.")
            print("Available teams: " + ", ".join(analyzer.team_names()))
            print("(Type 'back' to return to the menu.)")
        elif team == not_allowed:
            print("Please choose two different teams.")
        else:
            return team


def ask_venue(analyzer):
    """Keep asking until a venue is chosen. Returns None if the user types 'back'."""
    while True:
        text = input("Enter venue name: ").strip()
        if text.lower() == "back":
            return None
        if text.lower() == "list":
            print("\n".join(analyzer.venue_names()))
            continue
        matches = analyzer.find_venues(text)
        if not matches:
            print("Venue not found. Please try again.")
            print("(Type 'list' to see all venues or 'back' to return to the menu.)")
        elif len(matches) == 1:
            return matches[0]
        else:
            print("Several venues match:")
            for number, name in enumerate(matches, start=1):
                print(f"  {number}. {name}")
            picked = input("Enter the number of the venue: ").strip()
            if picked.isdigit() and 1 <= int(picked) <= len(matches):
                return matches[int(picked) - 1]
            print("Invalid input. Please try again.")


# --------------------------------------------------------------- handlers
def show_overview(ctx):
    print("\n" + report.format_overview(ctx["info"], ctx["log"], ctx["analyzer"]))


def show_team_performance(ctx):
    print("\n" + report.format_team_performance(ctx["analyzer"].team_performance()))


def show_toss(ctx):
    print("\n" + report.format_toss(ctx["analyzer"].toss_summary()))


def show_venue(ctx):
    analyzer = ctx["analyzer"]
    venue = ask_venue(analyzer)
    if venue is not None:
        print("\n" + report.format_venue(analyzer.venue_summary(venue)))


def show_top_players(ctx):
    print("\n" + report.format_top_players(ctx["analyzer"].top_players(10)))


def show_head_to_head(ctx):
    analyzer = ctx["analyzer"]
    first = ask_team(analyzer, "Enter first team: ")
    if first is None:
        return
    second = ask_team(analyzer, "Enter second team: ", not_allowed=first)
    if second is None:
        return
    print("\n" + report.format_head_to_head(analyzer.head_to_head(first, second)))


def show_charts(ctx):
    analyzer = ctx["analyzer"]
    while True:
        print(CHART_MENU)
        text = input("Enter your choice: ").strip()
        if not text.isdigit() or not 1 <= int(text) <= 5:
            print("Invalid input. Please enter a number from 1 to 5.")
            continue
        choice = int(text)
        if choice == 5:
            return
        functions = list(CHART_FUNCTIONS.values()) if choice == 4 else [CHART_FUNCTIONS[choice]]
        for function in functions:
            try:
                path = function(analyzer)
                print(f"Chart saved to {path}")
            except (ValueError, OSError) as error:
                print(f"Could not draw the chart: {error}")


def save_report(ctx):
    file_name = input("Enter file name: ")
    try:
        saved = report.save_report(file_name, ctx["analyzer"], ctx["info"], ctx["log"])
        print(f"Report saved to {saved}")
    except ValueError as error:
        print(f"Invalid input. {error}")
    except OSError as error:
        print(f"Could not save the report: {error}")


HANDLERS = {
    1: show_overview,
    2: show_team_performance,
    3: show_toss,
    4: show_venue,
    5: show_top_players,
    6: show_head_to_head,
    7: show_charts,
    8: save_report,
}


# ------------------------------------------------------------------- start
def load_dataset():
    """Load and clean the data. Returns the menu context dict, or None to quit."""
    candidates = [sys.argv[1]] if len(sys.argv) > 1 else DEFAULT_PATHS
    while True:
        target = next((p for p in candidates if os.path.isfile(p)), candidates[0])
        try:
            raw = data_loader.load_matches(target)
            info = data_loader.inspect_dataset(raw)
            clean, log = data_loader.clean_matches(raw)
            if clean.empty:
                raise ValueError("The file has no usable matches.")
            print(f"Loaded {info['rows']} rows from {target}")
            return {"analyzer": IPLAnalyzer(clean), "info": info, "log": log}
        except FileNotFoundError as error:
            print(error)
            print("Download matches.csv from the Kaggle 'IPL Complete Dataset' and put it in the data folder.")
        except ValueError as error:
            print(f"Problem with the dataset: {error}")
        entry = input("Enter the path to matches.csv (or press Enter to quit): ").strip().strip("\"'")
        if not entry:
            return None
        candidates = [entry]


def main():
    try:
        ctx = load_dataset()
        if ctx is None:
            return
        while True:
            print(MENU)
            choice = read_menu_choice()
            if choice is None:
                continue
            if choice in (0, 9):
                print("Thank you for using IPL Match Analyzer.")
                return
            HANDLERS[choice](ctx)
    except (KeyboardInterrupt, EOFError):
        print("\nThank you for using IPL Match Analyzer.")


if __name__ == "__main__":
    main()
