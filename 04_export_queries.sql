-- Run in SSMS (Baseball selected). Right-click results > Save Results As... > CSV (include headers)

-- 1) modeling_data.csv  (one row per pitcher, 2024)
SELECT ps.pitcher, s.player_name, s.team, s.salary, s.salary_source,
       ps.pitches, ps.games, ps.pitches_per_game, ps.batters_faced,
       ps.avg_velo, ps.avg_fastball_velo, ps.avg_spin, ps.avg_exit_velo_allowed,
       1.0 * ps.strikeouts / NULLIF(ps.batters_faced, 0) AS k_rate,
       1.0 * ps.walks      / NULLIF(ps.batters_faced, 0) AS bb_rate,
       1.0 * ps.whiffs     / NULLIF(ps.swings, 0)        AS whiff_rate,
       1.0 * ps.hard_hit   / NULLIF(ps.batted_balls, 0)  AS hard_hit_rate
FROM pitcher_seasons ps
JOIN pitcher_salaries s ON ps.pitcher = s.mlbam_id AND ps.game_year = s.season
WHERE ps.game_year = 2024 AND ps.batters_faced >= 100;

-- 2) monthly_trend.csv  (pitch-level, both seasons, for the time-series method)
SELECT game_year, MONTH(game_date) AS game_month, COUNT(*) AS pitches,
       AVG(CASE WHEN pitch_type IN ('FF','SI') THEN release_speed END) AS avg_fastball_velo,
       AVG(release_spin_rate) AS avg_spin,
       AVG(launch_speed) AS avg_exit_velo,
       1.0 * SUM(CASE WHEN launch_speed >= 95 THEN 1 ELSE 0 END)
           / NULLIF(SUM(CASE WHEN launch_speed IS NOT NULL THEN 1 ELSE 0 END), 0) AS hard_hit_rate
FROM statcast_pitches
GROUP BY game_year, MONTH(game_date)
ORDER BY game_year, game_month;
