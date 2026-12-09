# IPL Match Analyzer

A menu-driven Python program that analyses past IPL matches to answer one question:

> **Does winning the toss actually help a team win the match?**

It also reports team, venue and player performance, supports every finding with charts, and saves a summary report.

Built with **Python, Pandas, NumPy and Matplotlib**.

---

## Dataset

- **Source:** `matches.csv` from the [IPL Complete Dataset on Kaggle](https://www.kaggle.com/datasets/patrickb1912/ipl-complete-dataset-20082020)
- `deliveries.csv` is not used (it is only needed for the optional player statistics).

Columns the program relies on:

| Column | Used for |
|---|---|
| `season`, `date` | Season of each match (the date is the most reliable source) |
| `team1`, `team2` | The two teams |
| `toss_winner`, `toss_decision` | Toss analysis, and working out who batted first |
| `winner` | Results and win percentages (empty = no result) |
| `venue` | Venue analysis |
| `player_of_match` | Top 10 Player of the Match winners |
| `city` | Cleaned (missing values filled) but not analysed |

The program works with both the older (2008-2019) and the newer versions of the file.

**My download** (fill in from menu option 1):

- Columns: `TODO`
- Seasons covered: `TODO` to `TODO`
- Rows: `TODO`

---

## How to run

```bash
pip install -r requirements.txt

# put matches.csv in the data/ folder, then:
python main.py

# or give the path directly
python main.py path/to/matches.csv
```

If the file is missing the program says so and asks for another path instead of crashing.

### Menu

```
===== IPL MATCH ANALYZER =====
1. Dataset overview
2. Team performance
3. Toss analysis
4. Venue analysis
5. Top Player of the Match winners
6. Head-to-head record
7. Show charts
8. Save report
9. Exit
```

The menu repeats until you choose **9** (typing `0` also exits). Anything that is not a valid number shows `Invalid input. Please enter a number from 1 to 9.`

Helpful extras:

- Team names accept short forms (`MI`, `CSK`, `RCB`...) and unique partial names (`mumbai`).
- Venue names accept partial text (`chinnaswamy`); if several match, you pick from a numbered list. Type `list` to see all venues.
- Type `back` at any team/venue prompt to return to the menu.
- Option 8 saves a full report to `.txt`, or the team table to `.csv`, depending on the file name you type.

---

## Project structure

```
ipl-match-analyzer/
├── main.py           # menu, user input, error handling
├── data_loader.py    # load, inspect and clean the data (module)
├── analyzer.py       # IPLAnalyzer class: all calculations (class)
├── charts.py         # the three Matplotlib charts (module)
├── report.py         # text formatting + saving the report (module)
├── requirements.txt
├── data/             # put matches.csv here
└── charts/           # charts are saved here (PNG)
```

| Requirement | Where |
|---|---|
| Load data; show rows, columns, data types, missing values | `data_loader.load_matches`, `inspect_dataset` -> option 1 |
| Handle missing values; consistent teams, venues, seasons | `data_loader.clean_matches` |
| Matches played / won / win % per team | `IPLAnalyzer.team_performance` -> option 2 |
| Toss winner's win percentage | `IPLAnalyzer.toss_summary` -> option 3 |
| Batting first vs fielding first per venue | `IPLAnalyzer.venue_summary` -> option 4 |
| Top 10 Player of the Match | `IPLAnalyzer.top_players` -> option 5 |
| Head-to-head record | `IPLAnalyzer.head_to_head` -> option 6 |
| Save the summary | `report.save_report` -> option 8 |
| Exclude no-result matches from win % | `IPLAnalyzer.decided` (only matches with a winner) |
| Class + user-defined modules | `IPLAnalyzer`, `data_loader`, `charts`, `report` |
| Lists, tuples, dictionaries | rows are tuples in lists; results/menu handlers are dictionaries |
| Exception handling | missing/empty/wrong file, invalid menu input, unknown team/venue, unwritable report |
| File handling | reading the CSV, writing `.txt` / `.csv` reports, saving chart PNGs |

---

## Data cleaning decisions

Option 1 prints exactly what was changed in your copy of the data. In general:

- **Text columns** are trimmed; `NA`, `none`, blanks and similar become real missing values.
- **Duplicate matches** are removed.
- **Team names:** renamed franchises are merged so each team has one name:
  Delhi Daredevils -> **Delhi Capitals**, Kings XI Punjab -> **Punjab Kings**,
  Royal Challengers Bangalore -> **Royal Challengers Bengaluru**,
  Rising Pune Supergiants -> **Rising Pune Supergiant**.
  *Deccan Chargers* and *Sunrisers Hyderabad* are kept separate because they were different franchises.
- **Venue names:** the same ground spelled differently is merged (e.g. `M Chinnaswamy Stadium` / `M.Chinnaswamy Stadium`, `Feroz Shah Kotla` -> `Arun Jaitley Stadium`), and the city after the comma is dropped.
- **Seasons:** labels like `2007/08` or `2020/21` are converted to a single 4-digit year taken from the match date, so every season is one clean number.
- **Missing values:** missing `city` -> `Unknown`; missing `player_of_match` -> `No award`.
- **No-result matches** have no winner. They stay in the dataset (and count in the matches-per-season chart and in head-to-head "No result"), but are **excluded from every win percentage**. "Played" in the team table therefore means *played and decided*.
- Matches settled by a Super Over count as a win for the Super Over winner.

---

## Charts

Choose **7. Show charts** in the menu. Each chart opens in a window and is also saved as a PNG in `charts/`, so the images below appear once you commit that folder.

### 1. Bar chart - Matches won by each team

![Matches won by each IPL team](charts/wins_by_team.png)

**What it shows:** the total number of matches each team has won, sorted from most to fewest, with the exact number on top of each bar. Team names are on the x-axis, matches won on the y-axis.

**How to read it:** a taller bar means more wins. Remember that teams have not all played the same number of matches (some franchises joined later or left early), so a short bar does not always mean a weak team. For a fair comparison use the **Win %** column in option 2.

### 2. Pie chart - Did the toss winner win the match?

![Did the toss winner win the match?](charts/toss_result.png)

**What it shows:** the share of decided matches in which the team that won the toss also won the match, versus lost it. This is the chart that answers the project's main question.

**How to read it:** if the toss really gave an advantage, the "won" slice would be clearly bigger than half. If it is close to a 50/50 split, winning the toss is about as useful as a coin flip. Option 3 also runs a simple significance check (a z-test against 50%) so the conclusion does not rest on eyeballing the chart.

### 3. Line chart - Matches played in each season

![Matches played in each IPL season](charts/matches_per_season.png)

**What it shows:** how many matches were played in each season, with the count labelled at each point. Seasons are on the x-axis, matches played on the y-axis.

**How to read it:** rises show the league growing (more teams and more matches); dips show shorter seasons or those with fewer teams. It also tells you how much data sits behind each season, which matters when judging any trend.

---

## Findings

> Fill this section in from your own run (options 2-5) so the numbers match your download.

- **Toss winner win percentage:** `TODO`% of `TODO` matches with a winner (z = `TODO`)
- **Toss winner chose to bat first / field first:** `TODO`% / `TODO`%
- **Conclusion:** `TODO` (the program prints this under option 3)
- **Best win % team:** `TODO` (`TODO`%)
- **Most Player of the Match awards:** `TODO` (`TODO`)
- **Venue observation:** `TODO`

---

## Sample run

```
Enter your choice: 3

Toss analysis
-------------
Matches with a winner       : 200
Toss winner won the match   : 104
Toss winner lost the match  : 96
Toss winner win percentage  : 52.00%
```

(Illustrative figures only - run the program on your data for the real numbers.)
