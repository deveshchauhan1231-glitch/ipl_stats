# IPL Player Comparator

A desktop app to compare two IPL players head-to-head across batting, bowling, and fielding stats — built from ball-by-ball data.

## Features

- **Batting** — runs, highest score, innings, average, strike rate, dot ball %
- **Bowling** — wickets, best figure (W/R format), bowling average, economy
- **Fielding** — career catches
- Dark-themed GUI with scrollable stat panels per player

## Requirements
```bash
pip install pandas
```

> `tkinter` comes built-in with standard Python installations.

## Usage

1. Clone the repo and run:
```bash
python ipl_comparator.py
```
2. Click **Browse** and load your IPL ball-by-ball CSV
3. Enter two player names exactly as they appear in the dataset
4. Hit ** Compare Players**

## Dataset

Expects a ball-by-ball CSV with at least these columns:

| Column | Description |
|---|---|
| `batter` | Batter name |
| `bowler` | Bowler name |
| `fielders` | Fielder name |
| `runs_batter` | Runs scored by batter |
| `runs_total` | Total runs on delivery |
| `wicket_kind` | Type of dismissal |
| `extra_type` | Extra type (e.g. LEGBYES) |
| `valid_ball` | Whether ball counts toward over |
| `match_id` | Unique match identifier |

Compatible with the IPL ball-by-ball dataset.

## Notes

- Player names are case-sensitive — match exactly as in the CSV
- Best bowling figure is computed from the match with most wickets taken
