"""
sicbo_simulation.py — 骰寶蒙地卡羅模擬(Phase 3)

模擬 N 局骰寶(三顆公正骰),逐局寫入 SQLite,供 Phase 4 SQL 驗證使用。

資料表 schema:
    rolls(roll_id, d1, d2, d3, total, is_triple)

設計說明:
- 使用 executemany 批量寫入(百萬筆逐筆 INSERT 會慢一個數量級)
- roll_id 為流水號;收斂性分析可直接用 roll_id 區間切樣本
  (前 1 萬局 / 前 10 萬局 / 全部 100 萬局),不需另設 batch 欄位
- random.seed 可選:設定後結果可重現(reproducible),
  報告中呈現的數據建議固定 seed,方便他人驗證
"""

import random
import sqlite3
import time
from pathlib import Path

N = 1_000_000          # 模擬局數
SEED = 42              # 固定隨機種子(設為 None 則每次不同)

# 以「本程式檔案的位置」定位專案根目錄,再指向 data/——
# 這樣無論從哪個資料夾執行(cmd、PyCharm、VS Code),路徑永遠正確。
# (相對路徑 "../data" 是相對於「執行時所在目錄」,換個地方執行就會壞)
BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "sicbo.db"


def simulate(n: int, seed=None):
    """擲 n 局,回傳 [(roll_id, d1, d2, d3, total, is_triple), ...]"""
    rng = random.Random(seed)
    rows = []
    for i in range(1, n + 1):
        d1 = rng.randint(1, 6)
        d2 = rng.randint(1, 6)
        d3 = rng.randint(1, 6)
        total = d1 + d2 + d3
        is_triple = 1 if d1 == d2 == d3 else 0
        rows.append((i, d1, d2, d3, total, is_triple))
    return rows


def write_db(rows, db_path):
    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()
    cur.execute("DROP TABLE IF EXISTS rolls")
    cur.execute("""
        CREATE TABLE rolls (
            roll_id   INTEGER PRIMARY KEY,
            d1        INTEGER NOT NULL CHECK (d1 BETWEEN 1 AND 6),
            d2        INTEGER NOT NULL CHECK (d2 BETWEEN 1 AND 6),
            d3        INTEGER NOT NULL CHECK (d3 BETWEEN 1 AND 6),
            total     INTEGER NOT NULL,
            is_triple INTEGER NOT NULL CHECK (is_triple IN (0, 1))
        )
    """)
    cur.executemany("INSERT INTO rolls VALUES (?, ?, ?, ?, ?, ?)", rows)
    conn.commit()
    conn.close()


if __name__ == "__main__":
    DB_PATH.parent.mkdir(exist_ok=True)   # data/ 不存在就自動建立
    t0 = time.time()
    rows = simulate(N, SEED)
    write_db(rows, DB_PATH)
    print(f"完成:{N:,} 局已寫入 {DB_PATH}(耗時 {time.time() - t0:.1f} 秒)")
