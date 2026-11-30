-- 01_create_tables.sql
-- Run in SSMS with the Baseball database selected.

CREATE TABLE statcast_pitches (
    game_date DATE, game_year INT, pitcher INT, player_name VARCHAR(100), pitch_type VARCHAR(10),
    release_speed FLOAT, release_spin_rate FLOAT, launch_speed FLOAT, launch_angle FLOAT,
    events VARCHAR(50), description VARCHAR(50), home_team VARCHAR(5), away_team VARCHAR(5),
    inning_topbot VARCHAR(5), p_throws VARCHAR(2), game_pk INT, at_bat_number INT, pitch_number INT
);

CREATE TABLE pitcher_salaries (
    mlbam_id INT, player_name VARCHAR(100), season INT, team VARCHAR(50), salary BIGINT
);
GO
-- Salary source flag: 'usatoday' = reported salary, 'assumed_minimum' = assumed league minimum
ALTER TABLE pitcher_salaries ADD salary_source VARCHAR(20);
GO
-- Pitch data is loaded from the CSVs made by data_pull/01_pull_statcast.py:
--   SSMS > right-click database > Tasks > Import Flat File (tick Allow Nulls on every column)
--   into staging tables stg_2023 / stg_2024, then:
--
-- INSERT INTO statcast_pitches
-- SELECT TRY_CAST(game_date AS DATE), TRY_CAST(game_year AS INT), TRY_CAST(pitcher AS INT), player_name, pitch_type,
--        TRY_CAST(release_speed AS FLOAT), TRY_CAST(release_spin_rate AS FLOAT), TRY_CAST(launch_speed AS FLOAT),
--        TRY_CAST(launch_angle AS FLOAT), events, description, home_team, away_team, inning_topbot, p_throws,
--        TRY_CAST(game_pk AS INT), TRY_CAST(at_bat_number AS INT), TRY_CAST(pitch_number AS INT)
-- FROM stg_2023;   -- repeat for stg_2024, then DROP both staging tables
GO
CREATE INDEX ix_pitcher_year ON statcast_pitches (pitcher, game_year);
-- Expected: 1,485,290 rows (749,058 for 2023 + 736,232 for 2024)
