# 資料來源與授權清單

標示「待組員填寫」的項目，請由當初取得資料或素材的人確認，不要猜。

## 資料

| 資料 | 來源 | 用在哪裡 | 授權／可否重新散布 |
| --- | --- | --- | --- |
| 1993 年 353 位球員（`mlb1.new.xlsx`） | Wooldridge《Introductory Econometrics》MLB1 資料集。資料說明：薪資取自 1993-04-11 New York Times，成績取自 The Baseball Encyclopedia 第 9 版，城市資料取自 Statistical Abstract of the United States | 方法二建模 | 教科書公開教學資料；重新散布條件待組員確認 |
| 2026 年 14 位球員（`players_2026.csv`） | 組員查詢 [Baseball-Reference](https://www.baseball-reference.com/) 後手動整理 | 方法一建模、方法二驗證 | 使用條款待組員確認 |
| 開季平均薪資 | 美聯社（AP）。2026 年 534 萬美元：[AP study，2026-04](https://wtop.com/news/2026/04/ap-study-finds-mlbs-average-salary-was-a-record-5-34m-on-opening-day-with-mets-leading-spending-again/)；1993 年 1,076,089 美元的網址待組員填寫 | 把 1993 年預測值換算成 2026 年幣值 | 只引用數字並註明來源 |
| 2026 年最低年薪 78 萬美元 | 來源網址待組員填寫 | 預測值下限 | 只引用數字並註明來源 |
| 城市人口與所得 | [美國普查局](https://data.census.gov/table) | 查過，欄位不完整，**沒有放進模型** | 不適用 |

**關於「至少 3 份資料、2 個獨立來源」：** 實際進入分析的是 1993 年球員資料、2026 年球員資料和 AP 平均薪資。前兩份由不同來源取得；AP 是兩個彙總數字，用來連接兩個年代。AP 是否可算第三份資料，由教師認定。

## 軟體

| 項目 | 授權 |
| --- | --- |
| R、Python 與各套件 | 依各套件公開授權使用；版本見 `renv.lock`、`requirements.txt` |
| 本專題程式碼 | 待組員決定，目前沒有指定授權 |

## 圖片、影片與簡報素材

| 項目 | 來源與授權 |
| --- | --- |
| `compare_4models.png`、`compare_method2.png` | 本組用 R 自行繪製 |
| 簡報版型與圖片（含結尾的機器人圖） | 待組員填寫（例如 Canva 素材的授權） |
| 影片旁白與背景音樂 | 待組員填寫 |
| 影片字幕 | 由語音辨識產生後修正，仍有三句待確認（0:05、1:07、5:22） |

## AI 協助的檔案

資料檢查技能、敏感度檢查、交叉檢核程式，以及 README 與 `docs/` 的初稿由 Claude 產生，數字都由實際執行得到。組員檢查與修改的內容請補記在這裡：

- 檢查人／日期／修改內容：
