"""
build_excel_model.py — 產生 Phase 6 Excel 賠付模型(excel/sicbo_model.xlsx)

工作表:
  1. Payout Model — 全注型賠付表:賠率/骰法數為輸入(藍字),
     機率/EV/House Edge 全部為 Excel 公式(黑字),改賠率即時重算
  2. Sensitivity — 總和注賠率敏感度分析:賠率 × 注型 的 House Edge 矩陣
  3. Single Die — 單骰多段賠付分解模型

配色依業界慣例:藍 = 輸入、黑 = 公式、黃底 = 關鍵假設。
"""

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
OUT = BASE / "excel" / "sicbo_model.xlsx"

ARIAL = "Arial"
BLUE = Font(name=ARIAL, color="0000FF")
BLACK = Font(name=ARIAL, color="000000")
BOLD = Font(name=ARIAL, bold=True)
HDR_FILL = PatternFill("solid", start_color="D9E1F2")
YELLOW = PatternFill("solid", start_color="FFFF00")
THIN = Border(bottom=Side(style="thin", color="BFBFBF"))
CENTER = Alignment(horizontal="center")

# (名稱, 賠率, 骰法數)——賠率與骰法數為輸入,其餘皆公式
BETS = [
    ("大 Big",              1,   105),
    ("小 Small",            1,   105),
    ("指定圍骰 Triple(1)",  150, 1),
    ("全圍 Any Triple",     24,  6),
    ("指定對子 Pair(3)",    8,   16),
    ("總和 4 / 17",         50,  3),
    ("總和 5 / 16",         18,  6),
    ("總和 6 / 15",         14,  10),
    ("總和 7 / 14",         12,  15),
    ("總和 8 / 13",         8,   21),
    ("總和 9 / 12",         6,   25),
    ("總和 10 / 11",        6,   27),
]

wb = Workbook()

# ---------- Sheet 1: Payout Model ----------
ws = wb.active
ws.title = "Payout Model"
ws["A1"] = "骰寶賠付模型(藍字 = 可調輸入;黑字 = 公式,改賠率即時重算)"
ws["A1"].font = BOLD

ws["A3"] = "樣本空間"
ws["B3"] = 216
ws["B3"].font = BLUE
ws["B3"].fill = YELLOW
ws["C3"] = "6³ = 216,所有機率之分母"
ws["C3"].font = Font(name=ARIAL, italic=True, size=9)

headers = ["注型", "賠率 (1賠X)", "骰法數", "機率", "EV(每押1元)", "House Edge"]
for c, h in enumerate(headers, 1):
    cell = ws.cell(row=5, column=c, value=h)
    cell.font = BOLD
    cell.fill = HDR_FILL
    cell.alignment = CENTER

r0 = 6
for idx, (name, payout, ways) in enumerate(BETS):
    r = r0 + idx
    ws.cell(row=r, column=1, value=name).font = BLACK
    p = ws.cell(row=r, column=2, value=payout); p.font = BLUE
    w = ws.cell(row=r, column=3, value=ways);   w.font = BLUE
    # 機率 = 骰法數 / 216
    ws.cell(row=r, column=4, value=f"=C{r}/$B$3").font = BLACK
    # EV = P(win)*payout − P(lose)*1(退還本金制)
    ws.cell(row=r, column=5, value=f"=D{r}*B{r}-(1-D{r})").font = BLACK
    # House Edge = −EV
    ws.cell(row=r, column=6, value=f"=-E{r}").font = BLACK
    for c in range(1, 7):
        ws.cell(row=r, column=c).border = THIN

last = r0 + len(BETS) - 1
for r in range(r0, last + 1):
    ws.cell(row=r, column=4).number_format = "0.0000"
    ws.cell(row=r, column=5).number_format = "0.0000;(0.0000)"
    ws.cell(row=r, column=6).number_format = "0.00%"

ws.cell(row=last + 2, column=1, value="註:總和注 11–17 依分布對稱性與 10–4 同值;單骰為多段賠付,見 Single Die 工作表。").font = Font(name=ARIAL, italic=True, size=9)
for col, wd in zip("ABCDEF", [22, 12, 10, 10, 14, 12]):
    ws.column_dimensions[col].width = wd

# ---------- Sheet 2: Sensitivity ----------
ws2 = wb.create_sheet("Sensitivity")
ws2["A1"] = "賠率敏感度分析:House Edge = 1 − (骰法數 × (賠率 + 1)) / 216"
ws2["A1"].font = BOLD
ws2["A2"] = "展示「調整賠率」對莊家優勢的槓桿——同一注型,不同賠率版本的 Edge 差異"
ws2["A2"].font = Font(name=ARIAL, italic=True, size=9)

# 縱軸:候選賠率;橫軸:三個代表性總和注(5/16、6/15、7/14)
sens_bets = [("總和 5 / 16", 6), ("總和 6 / 15", 10), ("總和 7 / 14", 15)]
ws2["A4"] = "賠率 \\ 注型"
ws2["A4"].font = BOLD
ws2["A4"].fill = HDR_FILL
for c, (name, ways) in enumerate(sens_bets, 2):
    cell = ws2.cell(row=4, column=c, value=f"{name}(骰法數)")
    cell.font = BOLD; cell.fill = HDR_FILL; cell.alignment = CENTER
    wcell = ws2.cell(row=5, column=c, value=ways)
    wcell.font = BLUE; wcell.alignment = CENTER
ws2["A5"] = "骰法數 →"
ws2["A5"].font = Font(name=ARIAL, italic=True, size=9)

odds_options = [10, 12, 14, 16, 18, 20, 24, 30]
for r, odds in enumerate(odds_options, 6):
    oc = ws2.cell(row=r, column=1, value=odds)
    oc.font = BLUE; oc.alignment = CENTER
    for c in range(2, 2 + len(sens_bets)):
        col = chr(ord("A") + c - 1)
        # Edge = 1 − ways*(odds+1)/216;負值代表玩家有利(印成負百分比警示)
        cell = ws2.cell(row=r, column=c,
                        value=f"=1-{col}$5*($A{r}+1)/216")
        cell.font = BLACK
        cell.number_format = "0.00%;[Red](0.00%)"
for col, wd in zip("ABCD", [14, 20, 20, 20]):
    ws2.column_dimensions[col].width = wd
ws2.cell(row=15, column=1, value="紅色括號 = 負 Edge(玩家期望值為正,賠率設定過高,莊家虧損)。").font = Font(name=ARIAL, italic=True, size=9)

# ---------- Sheet 3: Single Die ----------
ws3 = wb.create_sheet("Single Die")
ws3["A1"] = "單骰注型(押定某一點數)— 多段賠付模型"
ws3["A1"].font = BOLD

hdrs = ["出現顆數", "骰法數", "機率", "每段賠付(淨得)", "貢獻 EV"]
for c, h in enumerate(hdrs, 1):
    cell = ws3.cell(row=3, column=c, value=h)
    cell.font = BOLD; cell.fill = HDR_FILL; cell.alignment = CENTER

single = [(0, 125, -1), (1, 75, 1), (2, 15, 2), (3, 1, 3)]
for i, (k, ways, pay) in enumerate(single):
    r = 4 + i
    ws3.cell(row=r, column=1, value=k).font = BLACK
    wc = ws3.cell(row=r, column=2, value=ways); wc.font = BLUE
    ws3.cell(row=r, column=3, value=f"=B{r}/216").font = BLACK
    pc = ws3.cell(row=r, column=4, value=pay); pc.font = BLUE
    ws3.cell(row=r, column=5, value=f"=C{r}*D{r}").font = BLACK
    ws3.cell(row=r, column=3).number_format = "0.0000"
    ws3.cell(row=r, column=5).number_format = "0.0000;(0.0000)"

ws3["A9"] = "合計檢查(骰法數)"
ws3["B9"] = "=SUM(B4:B7)"
ws3["B9"].font = BLACK
ws3["A10"] = "總 EV"
ws3["B10"] = "=SUM(E4:E7)"
ws3["B10"].font = BLACK
ws3["B10"].number_format = "0.0000;(0.0000)"
ws3["A11"] = "House Edge"
ws3["B11"] = "=-B10"
ws3["B11"].font = BLACK
ws3["B11"].number_format = "0.00%"
for cell in ("A9", "A10", "A11"):
    ws3[cell].font = BOLD
for col, wd in zip("ABCDE", [18, 12, 10, 16, 12]):
    ws3.column_dimensions[col].width = wd

OUT.parent.mkdir(exist_ok=True)
wb.save(OUT)
print(f"已產生:{OUT}")
