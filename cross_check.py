# ============================================================
# Python 交叉檢核：用 Python 從原始資料重算 R 的結果，再逐項比對
#   方法一（salary_4models.R）：常數模型、簡單迴歸、Lasso、KNN
#   方法二（1001.R）：簡單迴歸、優化 OLS、優化 Gamma 迴歸、集成模型
# 不重算的部分：方法一的穩健迴歸（robustbase 的 MM 估計在 Python 沒有對應套件）
#
# 使用方式：和 players_2026.csv、mlb1.new.xlsx、r_reference.csv、cv_folds_1993.csv
#           放在同一個資料夾，執行 python cross_check.py
#   r_reference.csv 與 cv_folds_1993.csv 由 export_r_results.R 產生。
#   十折交叉驗證要用同一組分組才能和 R 比，所以分組由 R 匯出；
#   其他數字都由 Python 自己計算，r_reference.csv 只在最後比對時讀取。
# 需要套件：pip install numpy pandas openpyxl scikit-learn
# 輸出：cross_check_results.csv（每一項的 R 值、Python 值、差異、是否一致）
# ============================================================
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import lasso_path

HERE = Path(__file__).resolve().parent
results = {}                       # (區塊, 項目, 指標) -> Python 算出的值


def add_errors(section, item, actual, pred):
    """RMSE 用 log 薪資；平均與中位數絕對誤差的單位是萬美元。"""
    results[section, item, "RMSE(log)"] = np.sqrt(np.mean((np.log(pred) - np.log(actual)) ** 2))
    results[section, item, "MAE"] = np.mean(np.abs(pred - actual)) / 1e4
    results[section, item, "MdAE"] = np.median(np.abs(pred - actual)) / 1e4


# ---- 共用：最小平方法與 Gamma 迴歸 ----
def design(df, cols):
    """在解釋變數前面加上一欄 1（截距）。"""
    return np.column_stack([np.ones(len(df)), df[cols].to_numpy(float)])


def fit_ols(X, y):
    return np.linalg.lstsq(X, y, rcond=None)[0]


def fit_gamma(X, y, tol=1e-12):
    """Gamma 迴歸（log 連結）：反覆加權最小平方法，權重在這個組合下固定為 1。"""
    beta = fit_ols(X, np.log(y))
    for _ in range(100):
        eta = X @ beta
        mu = np.exp(eta)
        new = fit_ols(X, eta + (y - mu) / mu)
        if np.max(np.abs(new - beta)) < tol:
            return new
        beta = new
    raise RuntimeError("Gamma 迴歸沒有收斂")


def smearing(X, y_log, beta):
    """Duan 的 Smearing 修正：log 薪資換回美元時補回低估的部分。"""
    return np.mean(np.exp(y_log - X @ beta))


# ============================================================
# 方法一：14 位 2026 年球員，留一交叉驗證（LOOCV）
# ============================================================
p26 = pd.read_csv(HERE / "players_2026.csv")
for new, old in {"gamesyr": "games", "atbatsyr": "atbats", "runsyr": "runs", "hrunsyr": "hruns",
                 "rbisyr": "rbis", "sbyr": "sb", "bbyr": "bb", "soyr": "so",
                 "allstar_rate": "allstar"}.items():
    p26[new] = p26[old] / p26["years"]
p26["slugavg"] = (p26.hits + p26.doubles + 2 * p26.triples + 3 * p26.hruns) / p26.atbats
p26["lteamsal"] = np.log(p26.teamsal)

X_OLS = ["years", "gamesyr", "bavg", "hrunsyr", "rbisyr"]
X_KNN = ["years", "bavg", "slugavg", "hrunsyr", "rbisyr", "sbyr"]
X_LASSO = ["years", "gamesyr", "atbatsyr", "runsyr", "hrunsyr", "rbisyr", "sbyr", "bbyr", "soyr",
           "bavg", "slugavg", "fldperc", "allstar_rate", "lteamsal", "frstbase", "scndbase",
           "shrtstop", "thrdbase", "outfield", "catcher", "hispan", "black"]


def knn_predict(train, y, test, k):
    """標準化後找最像的 k 位球員，取 log 薪資平均。"""
    mu, sd = train.mean(axis=0), train.std(axis=0, ddof=1)
    dist = np.sqrt((((train - mu) / sd - (test - mu) / sd) ** 2).sum(axis=1))
    return y[np.argsort(dist, kind="stable")[:k]].mean()


def knn_nested(train, y, test):
    """k 只用訓練資料挑（內層再做一次 LOOCV）。"""
    n = len(y)
    mse = [np.mean([(y[i] - knn_predict(np.delete(train, i, 0), np.delete(y, i), train[i], k)) ** 2
                    for i in range(n)]) for k in range(1, 7)]
    return knn_predict(train, y, test, int(np.argmin(mse)) + 1)


def lasso_fit_predict(train, y, test, lambdas=None):
    """標準化後沿著一串 λ 配適 Lasso，回傳 λ 與每個 λ 的預測值。"""
    mu, sd = train.mean(axis=0), train.std(axis=0)
    keep = sd > 0                  # 訓練資料中完全沒有變化的變數不放進模型
    Z = (train[:, keep] - mu[keep]) / sd[keep]
    if lambdas is None:            # 和 glmnet 相同：從剛好全部刪光的 λ 往下取 100 個
        top = np.max(np.abs(Z.T @ (y - y.mean()))) / len(y)
        lambdas = np.geomspace(top, top * 0.01, 100)
    _, coef, _ = lasso_path(Z, y - y.mean(), alphas=lambdas, tol=1e-7, max_iter=100000)
    return lambdas, y.mean() + ((test[keep] - mu[keep]) / sd[keep]) @ coef


def lasso_nested(train, y, test):
    """λ 用內層 LOOCV 挑，取「一個標準誤」規則（glmnet 的 lambda.1se）。"""
    n = len(y)
    lambdas, pred = lasso_fit_predict(train, y, test)
    err = np.array([(y[i] - lasso_fit_predict(np.delete(train, i, 0), np.delete(y, i),
                                              train[i], lambdas)[1]) ** 2 for i in range(n)])
    cvm, se = err.mean(axis=0), err.std(axis=0) / np.sqrt(n - 1)
    best = np.argmin(cvm)
    return pred[np.argmax(cvm <= cvm[best] + se[best])]


y1, sal1, n1 = np.log(p26.salary.to_numpy(float)), p26.salary.to_numpy(float), len(p26)
XO, XK, XL = design(p26, X_OLS), p26[X_KNN].to_numpy(float), p26[X_LASSO].to_numpy(float)
loo = {m: np.empty(n1) for m in ["常數模型", "簡單迴歸", "Lasso", "KNN"]}
for i in range(n1):
    tr = np.arange(n1) != i
    loo["常數模型"][i] = y1[tr].mean()
    loo["簡單迴歸"][i] = XO[i] @ fit_ols(XO[tr], y1[tr])
    loo["Lasso"][i] = lasso_nested(XL[tr], y1[tr], XL[i])
    loo["KNN"][i] = knn_nested(XK[tr], y1[tr], XK[i])
for m, pred in loo.items():
    add_errors("方法一 LOOCV", m, sal1, np.exp(pred))
for v, b in zip(["(Intercept)"] + X_OLS, fit_ols(XO, y1)):
    results["方法一 係數", v, "係數"] = b

# ============================================================
# 方法二：1993 年 353 位球員
# ============================================================
COLS = ("salary teamsal nl years games atbats runs hits doubles triples hruns rbis bavg bb so sbases "
        "fldperc frstbase scndbase shrtstop thrdbase outfield catcher yrsallst hispan black whitepop "
        "blackpop hisppop pcinc gamesyr hrunsyr atbatsyr allstar slugavg rbisyr sbasesyr runsyr "
        "percwhte percblck perchisp blckpb hispph whtepw blckph hisppb lsalary").split()
d = pd.read_excel(HERE / "mlb1.new.xlsx", header=None, names=COLS, na_values=".")
d = d.apply(pd.to_numeric, errors="coerce")
d = d[(d.salary > 0) & (d.years > 0) & (d.atbats > 0) & (d.games > 0)]
d = d.dropna(subset=["hits", "doubles", "triples", "hruns", "bb", "sbases"])

POS = ["frstbase", "scndbase", "shrtstop", "thrdbase", "outfield"]
X_BASE = ["years", "gamesyr", "bavg", "hrunsyr", "rbisyr"]
X_V2 = ["years_cap", "fa_eligible", "post_fa_yrs", "gamesyr", "obp_approx", "iso",
        "sbasesyr", "allstar"] + POS


def add_features(df, ab, hits, bb, iso):
    """優化模型的變數：分段年資、上壘率近似值、純長打力。"""
    df["years_cap"] = df.years.clip(upper=16)
    df["fa_eligible"] = (df.years >= 6).astype(float)
    df["post_fa_yrs"] = (df.years_cap - 6).clip(lower=0)
    df["obp_approx"] = (hits + bb) / (ab + bb)
    df["iso"] = iso.clip(lower=0)


d["gamesyr"], d["sbasesyr"] = d.games / d.years, d.sbases / d.years
add_features(d, d.atbats, d.hits, d.bb, (d.doubles + 2 * d.triples + 3 * d.hruns) / d.atbats)
d = d.dropna(subset=X_BASE + X_V2).reset_index(drop=True)
results["方法二 資料", "1993 年樣本數", "筆數"] = len(d)

sal = d.salary.to_numpy(float)
ylog = np.log(sal)
XB, XV = design(d, X_BASE), design(d, X_V2)

b_base, b_ols, b_gam = fit_ols(XB, ylog), fit_ols(XV, ylog), fit_gamma(XV, sal)
resid = ylog - XV @ b_ols
sigma2 = resid @ resid / (len(d) - XV.shape[1])
t_ols = b_ols / np.sqrt(sigma2 * np.diag(np.linalg.inv(XV.T @ XV)))
for j, v in enumerate(["(Intercept)"] + X_V2):
    results["方法二 優化 OLS", v, "係數"] = b_ols[j]
    results["方法二 優化 OLS", v, "t 值"] = t_ols[j]
    results["方法二 優化 Gamma", v, "係數"] = b_gam[j]
for name, X, b in [("優化 OLS", XV, b_ols), ("簡單迴歸", XB, b_base)]:
    r2 = 1 - np.sum((ylog - X @ b) ** 2) / np.sum((ylog - ylog.mean()) ** 2)
    results["方法二 " + name, "整體模型", "R²"] = r2
    results["方法二 " + name, "整體模型", "Smearing"] = smearing(X, ylog, b)


def ten_fold(folds):
    """十折交叉驗證，回傳每個模型對 353 位球員的預測薪資。"""
    out = {m: np.empty(len(d)) for m in ["常數模型", "簡單迴歸", "優化 OLS", "優化 Gamma 迴歸"]}
    for f in np.unique(folds):
        tr, te = folds != f, folds == f
        out["常數模型"][te] = np.exp(ylog[tr].mean())      # 猜 log 薪資的平均，和方法一相同
        for name, X in [("簡單迴歸", XB), ("優化 OLS", XV)]:
            b = fit_ols(X[tr], ylog[tr])
            out[name][te] = np.exp(X[te] @ b) * smearing(X[tr], ylog[tr], b)
        out["優化 Gamma 迴歸"][te] = np.exp(XV[te] @ fit_gamma(XV[tr], sal[tr]))
    out["集成模型"] = (out["優化 OLS"] + out["優化 Gamma 迴歸"]) / 2
    return out


cv = ten_fold(pd.read_csv(HERE / "cv_folds_1993.csv").sort_values("row").fold.to_numpy())
for m, pred in cv.items():
    add_errors("方法二 1993 十折", m, sal, pred)

# ============================================================
# 方法二：套用到 13 位 2026 年球員（不含 Mullins）
# ============================================================
MULT, MIN_SAL = 5340000 / 1076089, 780000      # AP 平均薪資倍率、2026 年最低年薪
q = p26[p26.name != "cedric mullins"].copy()
a26 = q.salary.to_numpy(float)
q["sbasesyr"], q["allstar"] = q.sbyr, q.allstar_rate * 100
# 1001.R 只有 Suzuki 與 Bauers 用實際打數，其他人由出賽數推估；這裡照同樣的規則
exact = q.name.isin(["Seiya Suzuki", "Jake Bauers"])
ab = q.atbatsyr.where(exact, q.gamesyr * (d.atbats / d.games).mean())
add_features(q, ab, q.bavg * ab, q.bbyr, q.slugavg - q.bavg)
QV = design(q, X_V2)
QB = design(q.assign(bavg=q.bavg * 1000), X_BASE)         # 1993 年資料的打擊率以千分位記錄


def to_2026(x):
    return np.maximum(x * MULT, MIN_SAL)


pred = {
    "常數模型": np.array([np.exp(np.log(np.delete(a26, i)).mean()) for i in range(len(a26))]),
    "簡單迴歸": to_2026(np.exp(QB @ b_base) * smearing(XB, ylog, b_base)),
    "優化 OLS": to_2026(np.exp(QV @ b_ols) * smearing(XV, ylog, b_ols)),
    "優化 Gamma 迴歸": to_2026(np.exp(QV @ b_gam)),
}
pred["集成模型"] = (pred["優化 OLS"] + pred["優化 Gamma 迴歸"]) / 2
gap = np.log(a26) - np.log(pred["集成模型"])
pred["集成模型＋自由球員校準"] = np.maximum(
    pred["集成模型"] * np.exp([np.delete(gap, i).mean() for i in range(len(gap))]), MIN_SAL)
for m, x in pred.items():
    add_errors("方法二 2026 跨期", m, a26, x)

# ============================================================
# 逐項比對
# ============================================================
# 容許差異（相對誤差）：一般項目是百萬分之一。
# 兩種情況放寬到千分之二，原因都查過：
#   1. Gamma 迴歸：R 的 glm 預設在誤差變化小於 1e-8 時就停止，Python 會算到完全收斂。
#      把 R 的 epsilon 改成 1e-15 重跑，係數就和 Python 相同。
#   2. 2026 跨期：1001.R 手動輸入的球員數據只取到小數第 4 位，
#      Python 則由 players_2026.csv 的累計數據直接計算。
ref = pd.read_csv(HERE / "r_reference.csv")
ref["python"] = [results.get(key, np.nan) for key in zip(ref.section, ref.item, ref.metric)]
ref["diff"] = (ref.python - ref.value).abs()
loose = ref.section.isin(["方法二 優化 Gamma", "方法二 2026 跨期"]) | ref.item.isin(["優化 Gamma 迴歸", "集成模型"])
ref["tol"] = np.where(loose, 2e-3, 1e-6)
ref["ok"] = ref["diff"] <= ref.tol * ref.value.abs()
ref = ref.rename(columns={"value": "r"})
ref.to_csv(HERE / "cross_check_results.csv", index=False, encoding="utf-8-sig")

print("=== 各模型 RMSE(log)：R 與 Python ===")
for r in ref[ref.metric == "RMSE(log)"].itertuples():
    print(f"{r.section:<12} {r.item:<12}  R = {r.r:.4f}   Python = {r.python:.4f}   {'一致' if r.ok else '不一致'}")

print("\n=== 各區塊比對結果 ===")
for s, g in ref.groupby("section", sort=False):
    print(f"{s:<14} {g.ok.sum():>3} / {len(g):<3} 一致   最大相對差異 {(g['diff'] / g.r.abs()).max():.1e}")
print(f"\n合計 {ref.ok.sum()} / {len(ref)} 項一致")

# ---- 補充一：集成模型比常數模型低多少 ----
rmse_const = results["方法二 1993 十折", "常數模型", "RMSE(log)"]
rmse_ens = results["方法二 1993 十折", "集成模型", "RMSE(log)"]
print(f"\n補充一：1993 年十折驗證，集成模型的 RMSE(log) 比常數模型（{rmse_const:.3f}）低 {1 - rmse_ens / rmse_const:.1%}")

# ---- 補充二：換 20 組不同的隨機分組，看十折結果是否只是剛好 ----
rng = np.random.default_rng(37)
runs = [ten_fold(rng.permutation(np.arange(len(d)) % 10)) for _ in range(20)]
print("補充二：換 20 組隨機分組的 RMSE(log) 範圍")
for m in ["簡單迴歸", "優化 OLS", "優化 Gamma 迴歸", "集成模型"]:
    e = [np.sqrt(np.mean((np.log(r[m]) - ylog) ** 2)) for r in runs]
    print(f"  {m:<12} {min(e):.3f} ～ {max(e):.3f}")

sys.exit(0 if ref.ok.all() else 1)
