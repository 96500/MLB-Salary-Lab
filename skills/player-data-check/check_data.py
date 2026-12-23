# 球員薪資資料檢查：建模前先跑，發現錯誤就停止（結束代碼 1），不會自動修改資料
# 用法：python check_data.py <資料檔> --schema 2026|1993
#   2026：players_2026.csv 的格式（有欄名、每列有球員姓名）
#   1993：mlb1.new.xlsx 的格式（沒有欄名，依 1001.R 的 47 欄順序）
# 需要套件：pandas、openpyxl（只有 1993 需要）
import argparse
import sys

import pandas as pd

COLS_2026 = ("name salary teamsal years games atbats runs hits doubles triples hruns rbis bavg "
             "bb so sb fldperc frstbase scndbase shrtstop thrdbase outfield catcher allstar "
             "hispan black").split()
COLS_1993 = ("salary teamsal nl years games atbats runs hits doubles triples hruns rbis bavg bb so "
             "sbases fldperc frstbase scndbase shrtstop thrdbase outfield catcher yrsallst hispan "
             "black whitepop blackpop hisppop pcinc gamesyr hrunsyr atbatsyr allstar slugavg rbisyr "
             "sbasesyr runsyr percwhte percblck perchisp blckpb hispph whtepw blckph hisppb "
             "lsalary").split()
POSITIONS = ["frstbase", "scndbase", "shrtstop", "thrdbase", "outfield", "catcher"]
# 模型會用到、不可缺漏的欄位
NEEDED = ["salary", "years", "games", "atbats", "hits", "doubles", "triples", "hruns", "rbis", "bavg", "bb"]


def check(path, schema):
    errors, warns = [], []
    if schema == "2026":
        df = pd.read_csv(path, dtype=str, keep_default_na=False, index_col=False)
        want = COLS_2026
        missing = [c for c in want if c not in df.columns]
        if missing:
            return len(df), [f"缺少欄位：{', '.join(missing)}"], warns
        label = df["name"].str.strip()
        dup = label[label.str.lower().duplicated(keep=False)]
        if len(dup):
            errors.append(f"球員姓名重複：{', '.join(sorted(set(dup)))}（合併時會讓列數膨脹）")
        num_cols = [c for c in want if c != "name"]
    else:
        df = pd.read_excel(path, header=None, dtype=str, na_filter=False)
        if df.shape[1] != len(COLS_1993):
            return len(df), [f"欄數應為 {len(COLS_1993)}，實際為 {df.shape[1]}"], warns
        df.columns = COLS_1993
        label = pd.Series([f"第 {i + 1} 列" for i in range(len(df))])
        if df.duplicated().any():
            errors.append(f"完全相同的列：{', '.join(label[df.duplicated()])}")
        num_cols = COLS_1993
    if len(df) == 0:
        return 0, ["沒有任何資料列"], warns

    # 1. 能不能轉成數字；空白與「.」視為缺漏
    num = pd.DataFrame(index=df.index)
    for c in num_cols:
        raw = df[c].str.strip()
        blank = raw.isin(["", "."])
        num[c] = pd.to_numeric(raw.where(~blank), errors="coerce")
        for i in df.index[num[c].isna() & ~blank]:
            errors.append(f"{label[i]}：{c} 不是數字（{raw[i]!r}）")
        if blank.any():
            text = f"{c} 有 {int(blank.sum())} 筆缺漏"
            (errors if c in NEEDED else warns).append(text)

    def flag(bad, text, to=errors):
        for i in df.index[bad.fillna(False).astype(bool)]:
            to.append(f"{label[i]}：{text(i)}")

    n = num
    # 2. 範圍
    for c in ["salary", "years", "games", "atbats"]:
        flag(n[c] <= 0, lambda i, c=c: f"{c} 必須大於 0（{n[c][i]:g}）")
    flag(n["years"] > 30, lambda i: f"years 超過 30（{n['years'][i]:g}），可能是欄位錯位")
    flag((n["years"] > 0) & (n["games"] / n["years"] > 162), lambda i: f"平均每年出賽 {n['games'][i] / n['years'][i]:.0f} 場，超過 162 場")
    # 3. 欄位之間的關係
    flag(n["hits"] > n["atbats"], lambda i: "安打數大於打數")
    flag(n["doubles"] + n["triples"] + n["hruns"] > n["hits"], lambda i: "長打數合計大於安打數")
    scale = 1000 if schema == "1993" else 1
    calc = n["hits"] / n["atbats"]
    flag((n["bavg"] / scale - calc).abs() > 0.002,
         lambda i: f"打擊率 {n['bavg'][i] / scale:.4g} 和安打÷打數 {calc[i]:.3f} 不符")
    # 4. 守備位置：0/1，而且每人只有一個
    pos = n[POSITIONS]
    flag(~pos.isin([0, 1]).all(axis=1), lambda i: "守備位置欄位出現 0、1 以外的值")
    flag(pos.isin([0, 1]).all(axis=1) & (pos.sum(axis=1) != 1),
         lambda i: f"守備位置有 {int(pos.sum(axis=1)[i])} 個（應為 1 個）", warns)
    return len(df), errors, warns


def main():
    ap = argparse.ArgumentParser(description="球員薪資資料檢查")
    ap.add_argument("path")
    ap.add_argument("--schema", choices=["2026", "1993"], required=True)
    a = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    rows, errors, warns = check(a.path, a.schema)
    print(f"檔案：{a.path}\n格式：{a.schema}\n資料列數：{rows}\n")
    print(f"錯誤 {len(errors)} 項")
    for e in errors:
        print(f"  [錯誤] {e}")
    print(f"提醒 {len(warns)} 項")
    for w in warns:
        print(f"  [提醒] {w}")
    print("\n結果：" + ("停止。請先回到原始資料確認並修正，再開始建模。" if errors
                     else "通過，可以開始建模。"))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
