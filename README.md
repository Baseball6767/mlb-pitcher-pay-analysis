# MLB Pitcher Pay vs. Performance

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24702260.svg)](https://doi.org/10.5281/zenodo.24702260)

**Course:** ISA 4060, Dr. David Olsen  
**Team:** Kiana Hoehne, Tai Matalolo, Carson Jones

## Research question

Are MLB teams overpaying or underpaying pitchers relative to their on-field performance, and can performance metrics predict a pitcher's "fair market" salary?

## Approach

1. Pull Statcast pitch-level data for 2023 and 2024 (about 1.49 million pitches) with `pybaseball`.
2. Load it into SQL Server and aggregate it to one row per pitcher per season (SQL).
3. Join the 2024 pitcher seasons to 2024 salaries from the USA Today MLB salary database (SQL).
4. In Python, apply ten analytical methods: descriptive statistics, visualization, correlation, linear regression, logistic regression, time series, k-means clustering, t-test/ANOVA, PCA, and Mann-Whitney U / chi-square.

The regression predicts log salary from performance and workload. A pitcher's residual (actual minus predicted salary) is the over/underpaid measure.

## Repository layout

| Path | What it holds |
| --- | --- |
| `data_pull/01_pull_statcast.py` | Pulls Statcast data for 2023 and 2024 into CSVs |
| `sql/01_create_tables.sql` | Creates the tables and loading notes |
| `sql/02_load_salaries.sql` | Loads the 547 pitcher salary rows |
| `sql/03_build_pitcher_seasons.sql` | Aggregates pitches to pitcher-seasons |
| `sql/04_export_queries.sql` | Exports `modeling_data.csv` and `monthly_trend.csv` |
| `sql/05_data_quality_checks.sql` | Duplicate, null, range and join-integrity checks |
| `sql/06_views_and_analysis.sql` | Views, CTEs and window-function analysis |
| `sql/07_export_modeling_v2.sql` | Exports `modeling_data_v2.csv` (2024 stats, salary, 2023 history) |
| `notebooks/ISA4060_analytical_methods.ipynb` | The ten analytical methods (also as `analytical_methods.py`) |
| `notebooks/ISA4060_predictive_models.ipynb` | Model comparison with cross-validation, random forest, two-part salary-floor model (also as `predictive_models.py`) |
| `data/pitcher_salaries_clean.csv` | Cleaned 2024 pitcher salary table used by the SQL load |
| `figures/` | Charts from the analysis |
| `docs/` | Project proposal |

## How to reproduce

1. `pip install -r requirements.txt`, then run `data_pull/01_pull_statcast.py` (about 20-30 minutes; produces `statcast_2023.csv` and `statcast_2024.csv`).
2. In SQL Server Management Studio, run `sql/01_create_tables.sql`, import the two CSVs into staging tables and insert them into `statcast_pitches` as described in that file (expected: 1,485,290 rows).
3. Run `sql/02_load_salaries.sql` (expected: 501 `usatoday` and 46 `assumed_minimum` rows).
4. Run `sql/03_build_pitcher_seasons.sql`, then the two queries in `sql/04_export_queries.sql`; save the results as `modeling_data.csv` and `monthly_trend.csv` with column headers.
5. Open `notebooks/ISA4060_analytical_methods.ipynb` in Google Colab, upload the two CSVs, and run all cells. (SSMS leaves the header row off by default: turn on Tools > Options > Query Results > SQL Server > Results to Grid > "Include column headers when copying or saving the results" before saving.)

Database credentials go in a local `.env` file (see `.env.example`); never commit it.

## Data notes

- **Statcast:** Baseball Savant via `pybaseball`, 2023 (749,058 pitches) and 2024 (736,232 pitches).
- **Salaries:** USA Today MLB salary database, 2024. Cash salary for the year; deferred payments and incentives are excluded, so large multi-year contracts can look small. No 2023 salary file was available, so salary analysis uses 2024 only.
- **Sample:** 2024 pitchers with at least 100 batters faced: 427 rows, of which 381 have a reported salary. 46 rookies and call-ups without a reported salary are assumed to earn the league minimum ($740,000), flagged `assumed_minimum`, and used only in a robustness check.
- **Role:** starter if 40 or more pitches per game, otherwise reliever (an approximation).

## Main findings

- Pay follows role and workload far more than performance: the fair-salary regression has R² = 0.13 (n = 381).
- Starters earn about 42% more than relievers at equal stats (median $3.15M vs $1.21M). Strikeout rate is the only performance measure positively linked to pay; fastball velocity is negatively linked, because many hard throwers are young players on rookie contracts.
- The most "overpaid" pitchers are veterans on large contracts (for example Scherzer, Verlander, Cole); the most "underpaid" are young starters on near-minimum deals (for example Ober, Ragans, Crawford).
- About 146 of 381 pitchers (38%) earn $800,000 or less, essentially the league minimum, which limits any linear model.
- Adding each pitcher's 2023 record and a veteran flag raises cross-validated R² from 0.07 to about 0.20, and a random forest reaches 0.23: pay tracks past performance and workload more than current-year skill (`notebooks/ISA4060_predictive_models.ipynb`).

## Limitations

Single-season salaries, excluded deferred money, assumed salaries for 46 pitchers, a weak overall fit, and a role definition based on pitches per game. Contract length, service time and age are not in the data and would likely explain much of the remaining variation.

## Citation / DOI

DOI: [10.5281/zenodo.24702260](https://doi.org/10.5281/zenodo.24702260)

Suggested citation: Jones, C., Hoehne, K., & Matalolo, T. (2026). *MLB Pitcher Pay vs. Performance* [Software and data]. Zenodo. https://doi.org/10.5281/zenodo.24702260
