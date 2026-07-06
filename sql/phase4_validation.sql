-- ============================================================================
-- phase4_validation.sql — 骰寶模擬結果之 SQL 驗證(Phase 4)
--
-- 前置:data/sicbo.db 已由 python/sicbo_simulation.py 產生(rolls 表,100 萬局)
-- 結構:
--   §1 理論值參照表(theory)
--   §2 總和分布驗證
--   §3 全注型 EV 驗證(核心)
--   §4 單骰注型分解驗證
--   §5 收斂性分析(1/√N)
-- ============================================================================


-- ============================================================================
-- §1 理論值參照表
-- 將 Phase 2 手算結果建成資料表,供後續 JOIN 對照(理論 EV 以分數精確換算)
-- ============================================================================
DROP TABLE IF EXISTS theory;
CREATE TABLE theory (
    bet_name     TEXT PRIMARY KEY,
    payout       REAL,      -- 賠率(1 賠 X,退還本金)
    ways         INTEGER,   -- 骰法數(/216)
    theo_prob    REAL,      -- 理論機率
    theo_ev      REAL       -- 理論期望值(每押 1 元)
);

INSERT INTO theory VALUES
    ('big',           1,   105, 105/216.0,   -6/216.0),
    ('small',         1,   105, 105/216.0,   -6/216.0),
    ('triple_1',      150,   1,   1/216.0,  -65/216.0),
    ('any_triple',    24,    6,   6/216.0,  -66/216.0),
    ('pair_3',        8,    16,  16/216.0,  -72/216.0),
    ('sum_4',         50,    3,   3/216.0,  -63/216.0),
    ('sum_5',         18,    6,   6/216.0, -102/216.0),
    ('sum_6',         14,   10,  10/216.0,  -66/216.0),
    ('sum_7',         12,   15,  15/216.0,  -21/216.0),
    ('sum_8',         8,    21,  21/216.0,  -27/216.0),
    ('sum_9',         6,    25,  25/216.0,  -41/216.0),
    ('sum_10',        6,    27,  27/216.0,  -27/216.0),
    ('single_3',      NULL, NULL, NULL,     -17/216.0);  -- 單骰:多段賠付,見 §4


-- ============================================================================
-- §2 總和分布驗證:模擬頻率 vs 理論機率(骰法數/216)
-- ============================================================================
WITH theo_dist(total, ways) AS (
    VALUES (3,1),(4,3),(5,6),(6,10),(7,15),(8,21),(9,25),(10,27),
           (11,27),(12,25),(13,21),(14,15),(15,10),(16,6),(17,3),(18,1)
)
SELECT r.total,
       COUNT(*)                                        AS sim_cnt,
       ROUND(COUNT(*) * 1.0 / (SELECT COUNT(*) FROM rolls), 6) AS sim_freq,
       ROUND(t.ways / 216.0, 6)                        AS theo_prob,
       ROUND(COUNT(*) * 1.0 / (SELECT COUNT(*) FROM rolls)
             - t.ways / 216.0, 6)                      AS diff
FROM rolls r
JOIN theo_dist t ON t.total = r.total
GROUP BY r.total
ORDER BY r.total;


-- ============================================================================
-- §3 全注型 EV 驗證(核心查詢)
-- 內層子查詢:對每一局結算 13 種注型各自的淨損益(payoff)
--   - 條件只寫一次,贏/輸的統計自然同步
--   - 賠付規則:中獎得「賠率」倍淨利,未中獎損失 1(本金退還制)
-- 外層:AVG(payoff) 即該注型的實際 EV
-- ============================================================================
WITH payoffs AS (
    SELECT
        -- 大:總和 11–17,圍骰通殺
        CASE WHEN total BETWEEN 11 AND 17 AND is_triple = 0
             THEN 1.0 ELSE -1.0 END                                AS p_big,
        -- 小:總和 4–10,圍骰通殺
        CASE WHEN total BETWEEN 4 AND 10 AND is_triple = 0
             THEN 1.0 ELSE -1.0 END                                AS p_small,
        -- 指定圍骰(押 1):111,賠 150
        CASE WHEN is_triple = 1 AND d1 = 1
             THEN 150.0 ELSE -1.0 END                              AS p_triple_1,
        -- 全圍:任意三同號,賠 24
        CASE WHEN is_triple = 1
             THEN 24.0 ELSE -1.0 END                               AS p_any_triple,
        -- 指定對子(押 3):至少兩顆 3,賠 8
        CASE WHEN (d1 = 3) + (d2 = 3) + (d3 = 3) >= 2
             THEN 8.0 ELSE -1.0 END                                AS p_pair_3,
        -- 指定總和 4–10(各為獨立注型;11–17 依對稱性同值,不重複驗證)
        CASE WHEN total = 4  THEN 50.0 ELSE -1.0 END               AS p_sum_4,
        CASE WHEN total = 5  THEN 18.0 ELSE -1.0 END               AS p_sum_5,
        CASE WHEN total = 6  THEN 14.0 ELSE -1.0 END               AS p_sum_6,
        CASE WHEN total = 7  THEN 12.0 ELSE -1.0 END               AS p_sum_7,
        CASE WHEN total = 8  THEN  8.0 ELSE -1.0 END               AS p_sum_8,
        CASE WHEN total = 9  THEN  6.0 ELSE -1.0 END               AS p_sum_9,
        CASE WHEN total = 10 THEN  6.0 ELSE -1.0 END               AS p_sum_10,
        -- 單骰(押 3):出現 1/2/3 顆賠 1/2/3
        -- 技巧:(d1=3) 在 SQLite 中為 0/1,三者相加即出現顆數
        CASE (d1 = 3) + (d2 = 3) + (d3 = 3)
             WHEN 0 THEN -1.0
             ELSE   ((d1 = 3) + (d2 = 3) + (d3 = 3)) * 1.0
        END                                                        AS p_single_3
    FROM rolls
)
SELECT 'big'        AS bet, ROUND(AVG(p_big),        6) AS actual_ev FROM payoffs
UNION ALL SELECT 'small',      ROUND(AVG(p_small),      6) FROM payoffs
UNION ALL SELECT 'triple_1',   ROUND(AVG(p_triple_1),   6) FROM payoffs
UNION ALL SELECT 'any_triple', ROUND(AVG(p_any_triple), 6) FROM payoffs
UNION ALL SELECT 'pair_3',     ROUND(AVG(p_pair_3),     6) FROM payoffs
UNION ALL SELECT 'sum_4',      ROUND(AVG(p_sum_4),      6) FROM payoffs
UNION ALL SELECT 'sum_5',      ROUND(AVG(p_sum_5),      6) FROM payoffs
UNION ALL SELECT 'sum_6',      ROUND(AVG(p_sum_6),      6) FROM payoffs
UNION ALL SELECT 'sum_7',      ROUND(AVG(p_sum_7),      6) FROM payoffs
UNION ALL SELECT 'sum_8',      ROUND(AVG(p_sum_8),      6) FROM payoffs
UNION ALL SELECT 'sum_9',      ROUND(AVG(p_sum_9),      6) FROM payoffs
UNION ALL SELECT 'sum_10',     ROUND(AVG(p_sum_10),     6) FROM payoffs
UNION ALL SELECT 'single_3',   ROUND(AVG(p_single_3),   6) FROM payoffs;

-- 對照理論值(JOIN theory 表):
-- SELECT t.bet_name, t.theo_ev, a.actual_ev, ROUND(a.actual_ev - t.theo_ev, 6) AS diff
-- FROM theory t JOIN (上面的查詢) a ON a.bet = t.bet_name;


-- ============================================================================
-- §4 單骰注型分解驗證:出現 0/1/2/3 顆「3」的頻率 vs 理論 125/75/15/1 (/216)
-- ============================================================================
SELECT (d1 = 3) + (d2 = 3) + (d3 = 3)                  AS count_of_3,
       COUNT(*)                                         AS sim_cnt,
       ROUND(COUNT(*) * 1.0 / (SELECT COUNT(*) FROM rolls), 6) AS sim_freq,
       CASE (d1 = 3) + (d2 = 3) + (d3 = 3)
            WHEN 0 THEN ROUND(125/216.0, 6)
            WHEN 1 THEN ROUND( 75/216.0, 6)
            WHEN 2 THEN ROUND( 15/216.0, 6)
            WHEN 3 THEN ROUND(  1/216.0, 6)
       END                                              AS theo_prob
FROM rolls
GROUP BY count_of_3
ORDER BY count_of_3;


-- ============================================================================
-- §5 收斂性分析:以 roll_id 區間取前 1 萬 / 前 10 萬 / 全部 100 萬局,
--    觀察「開大頻率」與理論值 105/216 的誤差是否依 1/√N 縮小
--    (N 每 ×100,誤差期望 ×1/10)
-- ============================================================================
SELECT '10k'   AS sample_size,
       ROUND(AVG(CASE WHEN total BETWEEN 11 AND 17 AND is_triple = 0
                      THEN 1.0 ELSE 0.0 END), 6)        AS big_freq,
       ROUND(AVG(CASE WHEN total BETWEEN 11 AND 17 AND is_triple = 0
                      THEN 1.0 ELSE 0.0 END) - 105/216.0, 6) AS diff
FROM rolls WHERE roll_id <= 10000
UNION ALL
SELECT '100k',
       ROUND(AVG(CASE WHEN total BETWEEN 11 AND 17 AND is_triple = 0
                      THEN 1.0 ELSE 0.0 END), 6),
       ROUND(AVG(CASE WHEN total BETWEEN 11 AND 17 AND is_triple = 0
                      THEN 1.0 ELSE 0.0 END) - 105/216.0, 6)
FROM rolls WHERE roll_id <= 100000
UNION ALL
SELECT '1M',
       ROUND(AVG(CASE WHEN total BETWEEN 11 AND 17 AND is_triple = 0
                      THEN 1.0 ELSE 0.0 END), 6),
       ROUND(AVG(CASE WHEN total BETWEEN 11 AND 17 AND is_triple = 0
                      THEN 1.0 ELSE 0.0 END) - 105/216.0, 6)
FROM rolls;
