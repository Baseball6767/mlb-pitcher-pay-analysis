# MLB Pitcher Pay vs. Performance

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
2. In SQL Server Management Studio, run `sql/01_create_tables.sql`, import the two CSVs into staging
