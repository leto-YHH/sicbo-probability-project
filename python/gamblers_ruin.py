"""
gamblers_ruin.py — 馬可夫鏈:賭徒破產問題(Phase 5)

情境:玩家帶本金 i 元進場,每局押 1 元買「大」(勝率 p = 105/216),
     贏 +1、輸 −1,直到「破產(0 元)」或「達標(N 元)離場」為止。

馬可夫鏈觀點:
- 狀態 = 玩家目前的資金餘額(0, 1, ..., N)
- 轉移機率:狀態 k → k+1 機率 p、k → k−1 機率 q = 1−p(0 < k < N)
- 0 與 N 為吸收態(absorbing states):進入後不再離開
- 無記憶性:下一步只取決於現在餘額,與怎麼走到這裡無關

理論解(教科書公式,r = q/p):
- 達標機率  P(i) = (r^i − 1) / (r^N − 1)
- 平均局數  E[T] = ( i − N · P(i) ) / (q − p)        (p ≠ q 時)

本程式:
1) 依公式計算理論值
2) 蒙地卡羅模擬 n_sessions 場完整人生,逐場寫入 sicbo.db 的 sessions 表
3) 印出理論 vs 模擬對照

註:每局押「大」的輸贏是機率 p 的伯努利事件,故模擬時直接抽 p,
    不需重擲三顆骰子——與擲骰在分布上完全等價,速度快一個數量級。
"""

import random
import sqlite3
import time
from pathlib import Path

# ---- 參數(皆可調整)-------------------------------------------------------
P_WIN = 105 / 216        # 押「大」單局勝率(Phase 2 理論值)
START = 20               # 進場本金 i
TARGET = 40              # 達標離場門檻 N(翻倍)
N_SESSIONS = 100_000     # 模擬場次
SEED = 42

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "sicbo.db"


# ---- 理論解 ----------------------------------------------------------------
def theory(p: float, i: int, n: int):
    """回傳 (達標機率, 破產機率, 平均局數)"""
    q = 1 - p
    r = q / p
    p_target = (r**i - 1) / (r**n - 1)
    e_rounds = (i - n * p_target) / (q - p)
    return p_target, 1 - p_target, e_rounds


# ---- 蒙地卡羅模擬 ----------------------------------------------------------
def simulate_sessions(p, start, target, n_sessions, seed=None):
    """模擬 n_sessions 場,回傳 [(session_id, outcome, n_rounds, max_bankroll)]"""
    rng = random.Random(seed)
    rows = []
    for sid in range(1, n_sessions + 1):
        bankroll = start
        peak = start
        rounds = 0
        while 0 < bankroll < target:
            bankroll += 1 if rng.random() < p else -1
            rounds += 1
            if bankroll > peak:
                peak = bankroll
        outcome = "target" if bankroll == target else "ruin"
        rows.append((sid, outcome, rounds, peak))
    return rows


def write_db(rows, db_path):
    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()
    cur.execute("DROP TABLE IF EXISTS sessions")
    cur.execute("""
        CREATE TABLE sessions (
            session_id   INTEGER PRIMARY KEY,
            outcome      TEXT    NOT NULL CHECK (outcome IN ('target', 'ruin')),
            n_rounds     INTEGER NOT NULL,
            max_bankroll INTEGER NOT NULL
        )
    """)
    cur.executemany("INSERT INTO sessions VALUES (?, ?, ?, ?)", rows)
    conn.commit()
    conn.close()


if __name__ == "__main__":
    p_target, p_ruin, e_rounds = theory(P_WIN, START, TARGET)
    print(f"── 理論(馬可夫鏈公式)──  本金 {START} → 目標 {TARGET},p = {P_WIN:.6f}")
    print(f"   達標機率 {p_target:.6f} | 破產機率 {p_ruin:.6f} | 平均局數 {e_rounds:.1f}")

    t0 = time.time()
    rows = simulate_sessions(P_WIN, START, TARGET, N_SESSIONS, SEED)
    write_db(rows, DB_PATH)

    n_target = sum(1 for r in rows if r[1] == "target")
    avg_rounds = sum(r[2] for r in rows) / len(rows)
    print(f"── 模擬({N_SESSIONS:,} 場,耗時 {time.time()-t0:.1f} 秒)──")
    print(f"   達標頻率 {n_target/N_SESSIONS:.6f} | 破產頻率 {1-n_target/N_SESSIONS:.6f} | 平均局數 {avg_rounds:.1f}")
    print(f"已寫入 sessions 表:{DB_PATH}")
