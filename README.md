# MLB Salary Lab（115-1 統計軟體 第 37 組）

用迴歸模型估計 MLB 球員依年資與場上表現「應該」拿多少薪水，並和實際合約比較。

- 組員：張博程、項飛皓、黃子昊、李孟轅（分工見網站「專題資訊」頁）
- 網站入口：`index.htm`（內容和 `index.html` 相同）
- 書面報告：`G37_Report.pdf`、`G37_Report.docx`
- GitHub：https://github.com/96500/MLB-Salary-Lab

## 最快的重跑方式（照著做就好）

**R（約 1 分鐘，第一次要另外等套件安裝）**

1. 解壓縮整包檔案，用 RStudio 打開 `run_all.R`。
2. 選單 Session → Set Working Directory → To Source File Location。
3. 按右上角的 **Source**。
4. 最後看到「全部一致，重跑成功。」就完成了，把畫面截圖留存。

**Python（約 1 分鐘）**

1. 用檔案總管打開同一個資料夾，在上方的網址列輸入 `cmd`，按 Enter，會跳出黑色視窗。
2. 在黑色視窗依序貼上這三行（不要貼進 `.py` 檔）：
   ```
   py -m pip install numpy pandas openpyxl scikit-learn
   py skills/player-data-check/check_data.py players_2026.csv --schema 2026
   py cross_check.py
   ```
3. 看到「通過，可以開始建模。」和「合計 98 / 98 項一致」就完成了，把畫面截圖留存。

如果出現「py 不是內部或外部命令」，請先從 python.org 安裝 Python，再重新開啟 `cmd`。

做完後把結果填進 `docs/RERUN_RECORD.md`。下面是固定版本環境與逐步執行的詳細說明。

## 檔案

| 檔案 | 用途 |
| --- | --- |
| `players_2026.csv` | 2026 年 14 位球員資料 |
| `mlb1.new.xlsx` | 1993 年 353 位球員資料（Wooldridge MLB1） |
| `run_all.R` | 一次跑完所有 R 程式並核對主要數字 |
| `salary_4models.R` | 方法一：四種模型與留一交叉驗證 |
| `1001.R` | 方法二：1993 年資料建模、十折交叉驗證、2026 年跨期驗證 |
| `plot_method2.R` | 執行 `1001.R` 並畫方法二比較圖 |
| `export_r_results.R` | 匯出 R 的結果給 Python 比對 |
| `cross_check.py` | 用 Python 重算並逐項比對，共 98 項 |
| `sensitivity_1993.R` | 檢查兩筆疑似登錄錯誤對結論的影響 |
| `skills/player-data-check/` | 可重用技能：建模前的資料檢查 |
| `docs/` | 資料字典、測試紀錄、來源與授權、會議與重跑紀錄表 |

## 環境

測試環境為 Ubuntu 24.04、R 4.3.3、Python 3.13.18。2026-12-24 也在 Windows（R 4.6.1、Python 3.14.3）重跑過，結果一致，見 `docs/RERUN_RECORD.md`。

Python（在專案資料夾執行）：

```
python -m venv .venv
.venv\Scripts\activate          （Mac／Linux：source .venv/bin/activate）
pip install -r requirements.txt
```

`requirements.txt` 的版本需要較新的 Python；如果安裝失敗，請改用 Python 3.13。

R（二選一）：

```r
# 固定版本：依 renv.lock 安裝到專案專用的套件庫
install.packages("renv"); renv::restore()

# 或直接安裝目前版本
install.packages(c("glmnet", "robustbase", "ggplot2", "ggrepel", "patchwork", "readxl", "car"))
```

`renv.lock` 記錄的是測試環境的套件版本，尚未實際測試過 `renv::restore()`。

## 執行順序

把工作目錄設在專案資料夾，依序執行。測試環境中每一步都在 10 秒內完成，不需要網路或 API。

```
python skills/player-data-check/check_data.py players_2026.csv --schema 2026
Rscript salary_4models.R
Rscript plot_method2.R
Rscript export_r_results.R
python cross_check.py
Rscript sensitivity_1993.R
```

在 RStudio 可以改用 `source("檔名.R", encoding = "UTF-8")`。`1001.R` 讀取的是 `data/mlb1.new.xlsx`；`plot_method2.R` 會自動建立這個資料夾並複製檔案。

## 預期結果

| 步驟 | 應該看到 |
| --- | --- |
| 資料檢查 | 「通過，可以開始建模。」 |
| `salary_4models.R` | RMSE(log)：簡單迴歸 0.486、穩健迴歸 0.491、常數模型與 Lasso 0.502、KNN 0.548 |
| `plot_method2.R` | 十折交叉驗證：集成模型與優化 OLS 0.667、優化 Gamma 0.668；2026 年：優化 OLS 0.411、集成模型 0.427 |
| `cross_check.py` | 「合計 98 / 98 項一致」 |
| `sensitivity_1993.R` | 優化 OLS 的 R²：0.736、0.738、0.739 |

容許差異：`cross_check.py` 一般項目為百萬分之一；Gamma 迴歸、集成模型與 2026 年項目為千分之二。

亂數種子：`salary_4models.R` 為 2026，`1001.R` 為 42。R 與 Python 的亂數不同，所以十折分組由 R 匯出給 Python 使用。

## 已知問題

- 2026 年驗證樣本只有 13 位球員，模型只略優於常數模型。
- 1993 年資料有兩筆疑似登錄錯誤（第 140、230 列），原始公開資料就是如此。目前的結果保留原值，修正後結論不變。
- 直接重跑 `build_site.py` 會讓研究方法頁的選單少掉「專題資訊」。
- 資料來源與授權見 `docs/SOURCES_AND_LICENSES.md`。
