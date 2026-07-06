-- ============================================================================
-- phase5_analysis.sql — 賭徒破產問題之 SQL 分析(Phase 5)
--
-- 前置:data/sicbo.db 已由 python/gamblers_ruin.py 產生(sessions 表,10 萬場)
-- 情境:本金 20、目標 40、每局押「大」(p = 105/216)
-- 理論值:達標機率 0.247611 | 破產機率 0.752389 | 平均局數 363.4
-- ============================================================================


-- §1 結局分布:達標 vs 破產(對照理論 0.2476 / 0.7524)
SELECT outcome,
       COUNT(*)                                                   AS sessions,
       ROUND(COUNT(*) * 1.0 / (SELECT COUNT(*) FROM sessions), 6) AS freq,
       ROUND(AVG(n_rounds), 1)                                    AS avg_rounds
FROM sessions
GROUP BY outcome;


-- §2 遊玩局數統計:平均、最短、最長(理論平均 363.4)
SELECT ROUND(AVG(n_rounds), 1) AS avg_rounds,
       MIN(n_rounds)           AS min_rounds,
       MAX(n_rounds)           AS max_rounds
FROM sessions;


-- §3 局數分布(百分位數):了解「一個玩家通常能玩多久」
--    營運視角:平均值受長尾拉高,中位數更貼近典型體驗
WITH ranked AS (
    SELECT n_rounds,
           ROW_NUMBER() OVER (ORDER BY n_rounds) AS rn,
           COUNT(*) OVER ()                      AS n
    FROM sessions
)
SELECT
    MAX(CASE WHEN rn = CAST(n * 0.25 AS INT) THEN n_rounds END) AS p25,
    MAX(CASE WHEN rn = CAST(n * 0.50 AS INT) THEN n_rounds END) AS median,
    MAX(CASE WHEN rn = CAST(n * 0.75 AS INT) THEN n_rounds END) AS p75,
    MAX(CASE WHEN rn = CAST(n * 0.95 AS INT) THEN n_rounds END) AS p95
FROM ranked;


-- §4 「差一點就成功」分析:破產者中,有多少人曾經非常接近目標?
--    max_bankroll 記錄場中資金最高點——馬可夫鏈無記憶性的殘酷展示:
--    曾經到過 39 元,不影響之後每一步的轉移機率
SELECT max_bankroll,
       COUNT(*) AS ruined_sessions
FROM sessions
WHERE outcome = 'ruin' AND max_bankroll >= 35
GROUP BY max_bankroll
ORDER BY max_bankroll DESC;


-- §5 局數分桶直方圖:遊玩時長的整體形狀(右偏長尾)
SELECT (n_rounds / 200) * 200        AS rounds_bucket,   -- 每 200 局一桶
       COUNT(*)                       AS sessions,
       SUBSTR('##################################################',
              1, COUNT(*) * 50 / (SELECT COUNT(*) FROM sessions
                                  GROUP BY n_rounds / 200
                                  ORDER BY COUNT(*) DESC LIMIT 1)) AS bar
FROM sessions
GROUP BY rounds_bucket
ORDER BY rounds_bucket
LIMIT 15;
