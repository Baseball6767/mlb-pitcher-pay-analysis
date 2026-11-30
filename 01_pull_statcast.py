"""Pull Statcast pitch-level data for 2023 and 2024 and save one CSV per season.

Run in Google Colab or locally:   pip install pybaseball pandas
Output: statcast_2023.csv and statcast_2024.csv (about 750k rows each), kept out of git (see .gitignore).
Each season is pulled in date chunks because Baseball Savant limits the size of one request.
"""
import os
import pandas as pd
from pybaseball import statcast

OUT_DIR = os.environ.get("STATCAST_OUT_DIR", ".")   # in Colab, point this at a folder in Google Drive

COLS = ["game_date", "game_year", "pitcher", "player_name", "pitch_type",
        "release_speed", "release_spin_rate", "launch_speed", "launch_angle",
        "events", "description", "home_team", "away_team", "inning_topbot",
        "p_throws", "game_pk", "at_bat_number", "pitch_number"]

def ranges(year):
    return [(f"{year}-03-20", f"{year}-04-30"), (f"{year}-05-01", f"{year}-05-31"),
            (f"{year}-06-01", f"{year}-06-30"), (f"{year}-07-01", f"{year}-07-31"),
            (f"{year}-08-01", f"{year}-08-31"), (f"{year}-09-01", f"{year}-10-05")]

def pull_season(year):
    parts = []
    for start, end in ranges(year):
        print(f"{year}: {start} to {end}")
        df = statcast(start_dt=start, end_dt=end)
        parts.append(df[COLS])
    season = pd.concat(parts, ignore_index=True)
    path = os.path.join(OUT_DIR, f"statcast_{year}.csv")
    season.to_csv(path, index=False)
    print(f"{year}: {len(season):,} rows saved to {path}")

if __name__ == "__main__":
    for y in (2023, 2024):
        pull_season(y)
