-- 03_build_pitcher_seasons.sql
-- Aggregates ~1.49M pitch rows to one row per pitcher per season (about 2,239 rows).
-- Run after 01_create_tables.sql and after the pitch data is loaded.
-- Definitions:
--   batters_faced  = distinct plate appearances (game + at-bat number)
--   fastballs      = pitch types FF (four-seam) and SI (sinker)
--   whiffs         = swinging strikes (incl. blocked, foul tips, missed bunts); swings = whiffs + fouls + balls in play
--   batted_balls   = pitches with a tracked exit speed (launch_speed not null; includes tracked foul balls)
--   hard_hit       = batted balls with exit speed >= 95 mph

DROP TABLE IF EXISTS pitcher_seasons;

SELECT
    pitcher,
    game_year,
    COUNT(*)                                             AS pitches,
    COUNT(DISTINCT game_pk)                              AS games,
    1.0 * COUNT(*) / COUNT(DISTINCT game_pk)             AS pitches_per_game,
    COUNT(DISTINCT CONCAT(game_pk, '-', at_bat_number))  AS batters_faced,
    AVG(release_speed)                                   AS avg_velo,
    AVG(CASE WHEN pitch_type IN ('FF','SI') THEN release_speed END) AS avg_fastball_velo,
    AVG(release_spin_rate)                               AS avg_spin,
    COUNT(DISTINCT CASE WHEN events IN ('strikeout','strikeout_double_play')
                        THEN CONCAT(game_pk, '-', at_bat_number) END) AS strikeouts,
    COUNT(DISTINCT CASE WHEN events = 'walk'
                        THEN CONCAT(game_pk, '-', at_bat_number) END) AS walks,
    SUM(CASE WHEN description IN ('swinging_strike','swinging_strike_blocked','foul_tip','missed_bunt')
             THEN 1 ELSE 0 END)                          AS whiffs,
    SUM(CASE WHEN description IN ('swinging_strike','swinging_strike_blocked','foul_tip','missed_bunt',
                                  'foul','foul_bunt','hit_into_play')
             THEN 1 ELSE 0 END)                          AS swings,
    SUM(CASE WHEN launch_speed IS NOT NULL THEN 1 ELSE 0 END) AS batted_balls,
    SUM(CASE WHEN launch_speed >= 95 THEN 1 ELSE 0 END)  AS hard_hit,
    AVG(launch_speed)                                    AS avg_exit_velo_allowed
INTO pitcher_seasons
FROM statcast_pitches
GROUP BY pitcher, game_year;

-- Sanity check (row for Justin Verlander, pitcher 434378, 2024). Expected:
--   pitches 1580, games 17, batters_faced 398, avg_fastball_velo ~93.46, avg_exit_velo_allowed ~82.35
-- Small differences in strikeouts/walks/whiffs/swings would mean a definition above differs from the original run.
SELECT * FROM pitcher_seasons WHERE pitcher = 434378 AND game_year = 2024;
