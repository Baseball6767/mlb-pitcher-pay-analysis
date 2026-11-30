-- 07_export_modeling_v2.sql
-- Modeling dataset v2: 2024 performance + salary, plus each pitcher's 2023 performance (NULL if he did not pitch
-- 50+ batters in 2023, i.e. a rookie or call-up). Save the results as modeling_data_v2.csv.
SELECT ps.pitcher, s.player_name, s.team, s.salary, s.salary_source,
       ps.pitches, ps.games, ps.pitches_per_game, ps.batters_faced,
       ps.avg_velo, ps.avg_fastball_velo, ps.avg_spin, ps.avg_exit_velo_allowed,
       1.0 * ps.strikeouts / NULLIF(ps.batters_faced, 0) AS k_rate,
       1.0 * ps.walks      / NULLIF(ps.batters_faced, 0) AS bb_rate,
       1.0 * ps.whiffs     / NULLIF(ps.swings, 0)        AS whiff_rate,
       1.0 * ps.hard_hit   / NULLIF(ps.batted_balls, 0)  AS hard_hit_rate,
       CASE WHEN p3.pitcher IS NOT NULL THEN 1 ELSE 0 END AS has_2023,
       p3.avg_fastball_velo                               AS velo_2023,
       1.0 * p3.strikeouts / NULLIF(p3.batters_faced, 0)  AS k_rate_2023,
       1.0 * p3.walks      / NULLIF(p3.batters_faced, 0)  AS bb_rate_2023,
       1.0 * p3.hard_hit   / NULLIF(p3.batted_balls, 0)   AS hard_hit_rate_2023,
       p3.batters_faced                                   AS batters_faced_2023
FROM pitcher_seasons ps
JOIN pitcher_salaries s ON ps.pitcher = s.mlbam_id AND ps.game_year = s.season
LEFT JOIN pitcher_seasons p3 ON p3.pitcher = ps.pitcher AND p3.game_year = 2023 AND p3.batters_faced >= 50
WHERE ps.game_year = 2024 AND ps.batters_faced >= 100;
