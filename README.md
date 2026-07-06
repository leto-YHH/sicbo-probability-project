# 骰寶(Sic Bo)機率設計與蒙地卡羅驗證

Sic Bo Probability Design & Monte Carlo Verification

## 專案簡介

以賭場經典遊戲「骰寶」為對象,完成從**遊戲規格 → 理論機率模型 → 蒙地卡羅模擬 → SQL 資料驗證 → 馬可夫鏈玩家分析 → Excel 建模**的完整機率設計流程。

本專案展示的核心能力:

- **機率論與排列組合**:216 種骰面組合的完整理論推導(列舉法、隔板法、動態規劃三法互驗)
- **期望值與莊家優勢計算**:全注型賠付表的 EV / House Edge 分析
- **蒙地卡羅方法**:Python 模擬百萬局,驗證理論模型正確性與收斂性(1/√N)
- **SQL 資料分析**:以 SQLite 對模擬資料進行分組統計、理論值交叉驗證
- **馬可夫鏈**:賭徒破產問題(Gambler's Ruin)理論解與模擬驗證
- **Excel 數學建模**:賠率敏感度分析與遊戲調性調整

## 專案結構

```
sicbo-probability-project/
├── README.md                 ← 你在這裡
├── docs/
│   ├── 00_project_plan.md    ← 六階段專案規劃
│   ├── 01_game_spec.md       ← Phase 1:遊戲規格文件
│   ├── 02_theoretical_analysis.md ← Phase 2:理論機率與期望值
│   ├── 03_simulation_and_validation.md ← Phase 3–4:模擬與 SQL 驗證
│   ├── 04_markov_gamblers_ruin.md ← Phase 5:馬可夫鏈分析
│   └── 05_final_report.md    ← Phase 6:整合報告
├── python/                   ← Phase 3:蒙地卡羅模擬程式
├── data/                     ← 模擬產生的 SQLite 資料庫
├── sql/                      ← Phase 4:驗證查詢(附註解)
└── excel/                    ← Phase 6:賠付表模型與敏感度分析
```

## 進度

- [x] Phase 1:遊戲規格文件
- [x] Phase 2:理論機率與期望值計算
- [x] Phase 3:蒙地卡羅模擬(Python + SQLite)
- [x] Phase 4:SQL 驗證與收斂性分析
- [x] Phase 5:馬可夫鏈 — Gambler's Ruin
- [x] Phase 6:Excel 模型與整合報告

## 如何重現

```bash
cd python
python sicbo_simulation.py    # 產生 data/sicbo.db(100 萬局,SEED=42)
python gamblers_ruin.py       # 追加 sessions 表(10 萬場)
python build_excel_model.py   # 產生 excel/sicbo_model.xlsx
# 之後以 SQLiteStudio 開啟 data/sicbo.db,執行 sql/ 內之查詢
```

固定 SEED = 42,任何人重跑可得到與 docs/ 報告完全一致的數字。

## 主要發現

- 「大/小」為全桌對玩家最友善注型(House Edge 2.78%),優勢來源為「圍骰通殺」規則
- 高賠率注型的抽水率普遍更高:指定圍骰賠 150 倍但 House Edge 達 30.09%
- 同一注型在不同賠率版本下 House Edge 差異巨大(總和 5/16:1賠18 → 47.2%;1賠30 → 13.9%),凸顯賠率設定即「遊戲調性」的核心槓桿
