import html
import os
from http.server import BaseHTTPRequestHandler, HTTPServer

# 圖檔、R 程式、資料檔和這個 .py 放在同一個資料夾（compare_4models.png、salary_4models.R、players_2026.csv）
BASE_DIR = os.path.dirname(os.path.abspath(__file__))


# ============================================================
# 共用版型：每一頁都有同樣的標題列、選單和頁尾
# ============================================================
LAYOUT = """<!DOCTYPE html>
<html lang="zh-TW">
<head>
	<meta charset="UTF-8">
	<meta name="viewport" content="width=device-width, initial-scale=1.0">
	<title>{title} | MLB Salary Lab</title>
	<style>
		body {{
			margin: 0;
			font-family: Arial, "Microsoft JhengHei", sans-serif;
			background-color: #0b1424;
			color: white;
		}}
		header {{
			background-color: #101e33;
			padding: 20px 50px;
			display: flex;
			justify-content: space-between;
			align-items: center;
		}}
		header h1 {{ color: #e63946; margin: 0; }}
		header h1 a {{ color: inherit; text-decoration: none; }}
		nav a {{
			color: white;
			text-decoration: none;
			margin-left: 25px;
		}}
		nav a:hover, nav a.active {{ color: #e63946; }}
		.hero {{ text-align: center; padding: 100px 20px; }}
		.hero h2 {{ font-size: 48px; margin-bottom: 20px; }}
		.hero p {{ color: #b8c4d6; font-size: 18px; }}
		.hero button {{
			background-color: #e63946;
			color: white;
			border: none;
			padding: 15px 30px;
			font-size: 16px;
			cursor: pointer;
			border-radius: 5px;
			margin-top: 20px;
		}}
		.hero button:hover {{ background-color: #b92532; }}

		/* ---- 內容頁共用 ---- */
		main {{ max-width: 960px; margin: 0 auto; padding: 50px 20px; line-height: 1.7; }}
		main h2 {{ font-size: 34px; margin-top: 0; }}
		.intro {{ color: #b8c4d6; }}
		.method {{
			background-color: #101e33;
			border-radius: 8px;
			padding: 30px;
			margin-top: 35px;
			border-left: 6px solid #e63946;
		}}
		.method.rejected {{ border-left-color: #6b7a90; }}
		.method h3 {{ margin-top: 0; font-size: 24px; }}
		.method h4 {{ color: #e63946; margin-bottom: 6px; }}
		.method.rejected h4 {{ color: #b8c4d6; }}
		.tag {{
			display: inline-block;
			font-size: 13px;
			padding: 3px 10px;
			border-radius: 20px;
			margin-left: 10px;
			vertical-align: middle;
			background-color: #e63946;
		}}
		.tag.grey {{ background-color: #6b7a90; }}
		table {{ border-collapse: collapse; width: 100%; margin: 10px 0; }}
		th, td {{ padding: 8px 12px; text-align: center; border-bottom: 1px solid #24344d; }}
		th {{ color: #b8c4d6; font-weight: normal; }}
		tr.best td {{ color: #ffd166; }}
		tr.baseline td {{ color: #8996a8; }}
		.note {{ color: #8996a8; font-size: 14px; }}
		.figure img {{ width: 100%; border-radius: 6px; background: white; }}
		.placeholder {{ color: #8996a8; text-align: center; padding: 80px 20px; }}

		/* ---- 補充資料（R 程式碼）---- */
		.supplement {{
			background-color: #101e33;
			border-radius: 8px;
			padding: 30px;
			margin-top: 35px;
			border-left: 6px solid #2a6f97;
		}}
		.supplement h3 {{ margin-top: 0; font-size: 24px; }}
		.downloads {{ display: flex; flex-wrap: wrap; gap: 12px; margin: 15px 0; }}
		.btn {{
			display: inline-block;
			background-color: #2a6f97;
			color: white;
			text-decoration: none;
			padding: 10px 18px;
			border-radius: 5px;
			font-size: 15px;
		}}
		.btn:hover {{ background-color: #1f5574; }}
		details {{ margin-top: 15px; }}
		summary {{ cursor: pointer; color: #b8c4d6; }}
		summary:hover {{ color: white; }}
		pre {{
			background-color: #0b1424;
			border: 1px solid #24344d;
			border-radius: 6px;
			padding: 16px;
			overflow-x: auto;
			max-height: 600px;
			font-size: 13px;
			line-height: 1.5;
		}}
		pre code {{ font-family: Consolas, "Courier New", monospace; color: #e0e6ef; background: none; padding: 0; border-radius: 0; }}
		code {{
			font-family: Consolas, "Courier New", monospace;
			background-color: #0b1424;
			color: #93c5fd;
			padding: 1px 6px;
			border-radius: 4px;
			font-size: 0.92em;
		}}

		footer {{ text-align: center; padding: 25px; color: #8996a8; }}
		@media (max-width: 720px) {{
			header {{ padding: 20px; flex-direction: column; gap: 18px; }}
			nav {{ display: flex; flex-wrap: wrap; justify-content: center; gap: 12px; }}
			nav a {{ margin-left: 0; }}
			.hero h2 {{ font-size: 36px; }}
			.method {{ padding: 20px; }}
			th, td {{ padding: 6px 4px; font-size: 14px; }}
		}}
	</style>
</head>
<body>
	<header>
		<h1><a href="index.html">MLB SALARY LAB</a></h1>
		<nav>{nav}</nav>
	</header>
{body}
	<footer>MLB Salary Lab © 2026</footer>
</body>
</html>"""

# 選單：(網址, 顯示文字)
NAV_ITEMS = [
	("index.html", "首頁"),
	("analytics.html", "溢價分析"),
	("players.html", "球員資料"),
	("predictor.html", "薪資試算"),
	("methodology.html", "研究方法"),
]


# ============================================================
# 各頁內容
# ============================================================
HOME = """	<section class="hero">
		<h2>MLB Salary Analysis</h2>
		<p>Exploring the Relationship Between<br>Player Performance and Salary</p>
		<p>透過數據分析，探索美國職棒球員薪資的影響因素。</p>
		<button onclick="showMessage()">開始探索</button>
	</section>
	<script>
		function showMessage() {
			alert("Welcome to MLB Salary Lab!");
		}
	</script>"""

METHODOLOGY = """	<main>
		<h2>研究方法</h2>
		<p class="intro">
			本研究比較兩種分析方法。方法一為<span style="color: #e63946;">初始想法</span>，但因僅有 14 筆球員樣本、數據量太少導致預測力不足且難以進行有效統計推論，最終未採用；
			方法二改以 353 筆大樣本資料建立跨期模型，擁有足夠多的數據驗證各項績效與薪資的顯著關係，為最終採用方法。以下說明兩者做法與結果。
		</p>

		<style>
			.toc { background: #101e33; border: 1px solid #24344d; border-radius: 8px; padding: 14px 20px; margin: 0 0 26px; }
			.toc b { color: #ffffff; margin-right: 10px; }
			.toc a { display: inline-block; color: #ffd166; text-decoration: none; margin: 4px 16px 4px 0; font-size: 15px; }
			.toc a:hover { text-decoration: underline; }
			html { scroll-behavior: smooth; }
			[id^="sec-"] { scroll-margin-top: 16px; }
			.back-top { display: block; text-align: right; font-size: 13px; color: #8996a8; text-decoration: none; margin-top: 14px; }
			.back-top:hover { color: #ffd166; }
			.fold { margin-top: 18px; }
			.fold > summary { display: inline-block; list-style: none; background: #2a6f97; color: #ffffff; padding: 10px 18px; border-radius: 5px; font-size: 15px; }
			.fold > summary::-webkit-details-marker { display: none; }
			.fold > summary:hover { background: #1f5574; }
			.fold > summary::before { content: "▼ 展開比對結果與程式碼"; }
			.fold[open] > summary::before { content: "▲ 收合"; }
		</style>
		<nav class="toc" id="sec-top">
			<b>目錄</b>
			<a href="#sec-m1">方法一：四種迴歸模型</a>
			<a href="#sec-m1-why">為什麼不採用方法一</a>
			<a href="#sec-m2">方法二：大樣本跨期模型</a>
			<a href="#sec-m2-result">方法二結果</a>
			<a href="#sec-m2-why">為什麼採用方法二</a>
			<a href="#sec-code">R 程式碼與資料</a>
			<a href="#sec-python">Python 交叉檢核</a>
		</nav>

		<!-- ===== 方法一：未採用 ===== -->
		<section class="method rejected" id="sec-m1">
			<h3>方法一：預測薪資之四種迴歸模型 <span class="tag grey">未採用</span></h3>

			<h4>資料處理與來源</h4>
			<p>
				使用 2026 年資料手動查詢之 14 位 MLB 球員。應變數為薪資log，
				解釋變數包含年資、每年出賽數、打擊率、每年全壘打、每年打點等，
				並由原始數據自行計算每年平均與長打率。
			</p>

			<h4>做法</h4>
			<p>比較四個模型，並以常數模型作為最低標準：</p>
			<ol start="0">
				<li><b>常數模型</b>：統一使用平均數猜測球員薪資</li>
				<li><b>簡單迴歸</b>：由大聯盟年資、平均每年出賽數、生涯打擊率、平均每年全壘打數、平均每年打點來解釋薪資</li>
				<li><b>Lasso</b>：放入 22 個候選變數，讓模型自動挑選</li>
				<li><b>穩健迴歸</b>：降低離群球員對係數的影響</li>
				<li><b>KNN 迴歸</b>：找最相似的 k 位球員，取其薪資平均</li>
			</ol>
			<p>
				評估方式為留一交叉驗證：每次拿掉一位球員，用其餘 13 位訓練模型後預測他。
				Lasso 的 λ 與 KNN 的 k 都在訓練資料內部再做一次交叉驗證。
			</p>

			<h4>結果（越小越好）</h4>
			<table>
				<tr><th>模型</th><th>RMSE（log）</th><th>平均絕對誤差（萬美元）</th><th>中位數誤差（萬美元）</th></tr>
				<tr class="baseline"><td>常數模型</td><td>0.502</td><td>402.3</td><td>317.0</td></tr>
				<tr class="best"><td>簡單迴歸</td><td>0.486</td><td>369.8</td><td>311.5</td></tr>
				<tr><td>Lasso</td><td>0.502</td><td>402.3</td><td>317.0</td></tr>
				<tr><td>穩健迴歸</td><td>0.491</td><td>369.2</td><td>309.1</td></tr>
				<tr><td>KNN（k = 4）</td><td>0.548</td><td>463.4</td><td>351.3</td></tr>
			</table>
			<p class="note">黃色為 RMSE 最低的模型；灰色為對照用的常數模型。</p>
			{figure}

			<h4 id="sec-m1-why">為什麼不採用</h4>
			<ul>
				<li><b>預測力幾乎等於平均</b>：表現最好的簡單迴歸，RMSE 只比常數模型低約 3%，平均仍差將近 370 萬美元。</li>
				<li><b>Lasso 把所有變數都刪掉了</b>：交叉驗證認為沒有任何變數值得保留，結果和常數模型完全相同。</li>
				<li><b>KNN 比亂猜還差</b>：14 位球員太少，最相似的球員其實並不相似。</li>
				<li><b>係數不可信</b>：簡單迴歸中只有年資顯著，而且方向為負（年資越高薪水越低），與常理不符；其餘變數都不顯著。</li>
				<li><b>根本原因是樣本太小</b>：14 筆資料要估計 5 個以上的參數，模型很容易只是在配合雜訊。</li>
			</ul>
			<a class="back-top" href="#sec-top">↑ 回到目錄</a>
		</section>

		<!-- ===== 方法二：最終採用 ===== -->
		<section class="method" id="sec-m2">
			<h3>方法二：大樣本跨期薪資模型 <span class="tag">最終採用</span></h3>

			<h4>資料處理與來源</h4>
			<p>
				訓練資料採用經典 MLB 開季薪資資料集（1993 年球季），經防呆清理與缺值過濾後共保留
				<b>353 位有效 MLB 球員樣本</b>（為方法一的 <b>25 倍</b>）。
				原始欄位包含薪資、大聯盟年資、生涯出賽、打數、安打、二壘打、三壘打、全壘打、打點、保送、盜壘、全明星入選與守備位置；
				我們進一步建構反映棒球經濟結構的衍生特徵：
			</p>
			<ul>
				<li><b>分段年資與上限設計</b>：設定年資上限防止極端外插，並依 MLB 6 年自由球員制度建立門檻變數（年資 ≥ 6）與自由球員後年資。</li>
				<li><b>進階打擊效率指標</b>：以近似上壘率與純長打力取代高度共線的傳統累計數據，搭配年均出賽、年均盜壘、全明星入選率以及 5 個守備位置虛擬變數（1B、2B、SS、3B、OF，以捕手為基準組）。</li>
				<li><b>跨期薪資換算與驗證資料</b>：透過 AP 公布的 2026 與 1993 年開季平均薪資倍率（4.9624 倍）將 1993 年模型估值換算至 2026 年幣值，並設定 2026 MLB 最低年薪下限（$780,000），最後以 13 位 2026 年實際 MLB 球員進行跨期樣本外驗證。</li>
			</ul>

			<h4>做法</h4>
			<p>在 353 位大樣本資料上比較下列模型，並以常數模型作為最低標準：</p>
			<ol start="0">
				<li><b>常數模型</b>：統一使用訓練集 log 薪資的平均猜測球員薪資（和方法一相同）</li>
				<li><b>簡單迴歸（OLS）</b>：沿用方法一的 5 個變數，並加上 Duan's Smearing 因子，修正對數薪資換回美元時的低估偏誤</li>
				<li><b>優化 OLS</b>：納入 6 年 FA 分段年資、OBP 近似值、純長打力 ISO、年均盜壘、全明星入選率與守備位置虛擬變數，並套用 Smearing 修正（1.220）</li>
				<li><b>優化 Gamma 迴歸</b>：改用 Gamma 廣義線性模型（GLM），直接對原始薪資建模，不需要 Smearing 修正</li>
				<li><b>集成模型（優化 OLS + 優化 Gamma）</b>：取優化 OLS 與優化 Gamma 迴歸預測值的平均，以平衡高低薪區間誤差；套用於 2026 自由球員市場時，另以留一交叉驗證（LOOCV）評估自由球員市場薪資校準</li>
			</ol>
			<p>
				評估採兩階段驗證：第一階段在 1993 年 353 筆訓練集上進行 <b>10-Fold 交叉驗證</b>；
				第二階段則<b>完全不以 2026 薪資重新訓練迴歸係數</b>，直接將 1993 模型透過 AP 薪資倍率換算後，在 13 位 2026 球員上檢驗跨期樣本外預測力。
			</p>

			<h4 id="sec-m2-result">結果（越小越好）</h4>
			<p><b>一、1993 大樣本（N = 353）10-Fold 交叉驗證結果（1993 年幣值）</b></p>
			<table>
				<tr><th>模型</th><th>RMSE（log）</th><th>平均絕對誤差（萬美元）</th><th>中位數誤差（萬美元）</th><th>MAPE（%）</th><th>MdAPE（%）</th></tr>
				<tr class="baseline"><td>常數模型（基準）</td><td>1.186</td><td>104.5</td><td>55.8</td><td>142.3%</td><td>77.6%</td></tr>
				<tr><td>簡單迴歸（OLS）</td><td>0.781</td><td>76.3</td><td>35.9</td><td>99.2%</td><td>52.8%</td></tr>
				<tr><td>優化 OLS</td><td>0.667</td><td>65.6</td><td>34.6</td><td>74.2%</td><td>41.0%</td></tr>
				<tr><td>優化 Gamma 迴歸</td><td>0.668</td><td>63.1</td><td>36.5</td><td>73.4%</td><td>42.3%</td></tr>
				<tr class="best"><td>集成模型</td><td>0.667</td><td>64.0</td><td>36.0</td><td>73.6%</td><td>41.6%</td></tr>
			</table>
			<p class="note">
				全樣本（N = 353）配適下，優化 OLS 解釋力達 <b>R² = 0.736（調整後 R² = 0.726，F = 72.76，p &lt; 2.2 × 10⁻¹⁶）</b>，
				較簡單迴歸（R² = 0.628）大幅提升，10-Fold CV 的 RMSE(log) 較常數基準下降約 <b>44%</b>。
			</p>

			<p style="margin-top: 22px;"><b>二、2026 年 13 位樣本外球員跨期預測對比（2026 年幣值，與方法一同指標對照）</b></p>
			<table>
				<tr><th>模型</th><th>RMSE（log）</th><th>平均絕對誤差（萬美元）</th><th>中位數誤差（萬美元）</th><th>MdAPE（%）</th></tr>
				<tr class="baseline"><td>常數模型（2026 LOOCV 對照）</td><td>0.428</td><td>385.6</td><td>348.6</td><td>30.9%</td></tr>
				<tr><td>簡單迴歸（OLS）</td><td>0.592</td><td>589.4</td><td>386.8</td><td>37.8%</td></tr>
				<tr class="best"><td>優化 OLS</td><td>0.411</td><td>376.5</td><td>302.9</td><td>37.0%</td></tr>
				<tr><td>優化 Gamma 迴歸</td><td>0.449</td><td>415.7</td><td>252.1</td><td>27.6%</td></tr>
				<tr><td>集成模型</td><td>0.427</td><td>396.1</td><td>277.5</td><td>33.4%</td></tr>
				<tr><td>集成模型 + 自由球員校準</td><td>0.450</td><td>412.8</td><td>305.8</td><td>28.4%</td></tr>
			</table>
			<p class="note">
				黃色為 2026 跨期驗證表現最佳的模型（優化 OLS 的 RMSE(log) 為 0.411，是唯一明顯低於常數模型 0.428 的模型；優化 Gamma 迴歸的中位數誤差最小，為 252.1 萬美元）。
				若將方法一重算為同樣 13 位球員，簡單迴歸的 RMSE(log) 為 0.439，優化 OLS 約低 6%；但受年代差距與樣本僅 13 人限制，2026 預測準確度只略有改善。
				套用自由球員薪資校準後可進一步壓低中位數百分比誤差（MdAPE 降至 28.4%），但對高年資老將（如 Paul Goldschmidt）略有放大效果，因此在預測工具中可自由選擇是否套用。
			</p>

			<p style="margin-top: 22px;"><b>三、大樣本統計顯著性檢定（優化 OLS 關鍵變數，N = 353）</b></p>
			<table>
				<tr><th>解釋變數</th><th>係數估計值</th><th>t 值</th><th>p 值</th><th>經濟與棒球意涵</th></tr>
				<tr><td>年資（上限 16）</td><td>+0.319</td><td>7.76</td><td>&lt; 0.001</td><td>前 6 年仲裁期薪資隨年資顯著攀升</td></tr>
				<tr><td>滿 6 年後年資</td><td>−0.380</td><td>−8.70</td><td>&lt; 0.001</td><td>進入自由市場後薪資斜率轉為平緩下修</td></tr>
				<tr><td>年均出賽場數</td><td>+0.013</td><td>8.88</td><td>&lt; 0.001</td><td>穩定出賽與耐戰度顯著推升薪資</td></tr>
				<tr><td>純長打力</td><td>+1.706</td><td>2.42</td><td>0.016</td><td>長打能力對薪資具顯著正向溢價</td></tr>
				<tr><td>全明星入選率 %</td><td>+0.015</td><td>6.77</td><td>&lt; 0.001</td><td>明星光環與頂尖聲譽顯著提高身價</td></tr>
			</table>

			{figure2}

			<h4 id="sec-m2-why">為什麼採用（如何解決方法一數據量不足的問題）</h4>
			<ul>
				<li><b>拒絕方法一的核心原因在於數據量太少</b>：方法一僅靠 14 位球員估計多組參數，樣本嚴重不足導致 Lasso 刪除所有變數、KNN 找不到真正相似的球員，且簡單迴歸的年資係數方向違背常理，無法提出具有統計說服力的結論。</li>
				<li><b>方法二擁有 353 筆大樣本作為充分證明</b>：樣本數擴大至方法一的 25 倍後，模型整體解釋力達 R² = 0.736，10-Fold CV 誤差較常數模型低約 44%，足以穩健證明各項場上表現與年資對薪資的真實影響。</li>
				<li><b>變數方向完全符合 MLB 薪資制度與棒球直覺</b>：在大樣本支持下，模型清楚分離出「前 6 年仲裁期薪資快速成長」與「滿 6 年進入自由市場後隨年資平緩修正」的非線性軌跡，並驗證年均出賽、純長打力與全明星資歷皆具顯著正向溢價。</li>
				<li><b>有效修正高年資外插</b>：相較簡單迴歸將 16 年資歷的 Paul Goldschmidt 過度外插至 3,478 萬美元，方法二透過年資上限與集成架構大幅收斂誤差，跨期套用至 2026 樣本外球員時，RMSE(log) 為 0.411～0.427、中位數誤差為 252～278 萬美元，在同樣 13 位球員上略優於方法一，並具備完整的 95% 預測區間與雙模式輸入彈性，可直接用於「<a href="predictor.html" style="color: #ffd166;">薪資試算</a>」互動工具。</li>
			</ul>
			<a class="back-top" href="#sec-top">↑ 回到目錄</a>
		</section>

		<!-- ===== 補充資料：R 程式碼 ===== -->
		<section class="supplement" id="sec-code">
			<h3>補充資料：R 程式碼與資料</h3>
			<p>
				<b>方法二（最終採用）</b>使用 R 語言內建統計函式搭配 <code>readxl</code>（讀取 Excel）與選用套件 <code>car</code>（VIF 檢定）完成。
				下載 <code>1001.R</code> 與 <code>mlb1.new.xlsx</code>（放入工作目錄下的 <code>data/</code> 資料夾，或將讀取路徑改為同層目錄）即可重現所有大樣本驗證結果、2026 跨期預測與互動函式。
			</p>
			<div class="downloads">
				<a class="btn" href="1001.R" download>下載方法二 R 程式（1001.R）</a>
				<a class="btn" href="mlb1.new.xlsx" download>下載方法二資料（mlb1.new.xlsx）</a>
			</div>
			<p class="note">
				方法二建議安裝套件：install.packages(c("readxl", "car"))
			</p>
			{rcode2}

			<hr style="border: none; border-top: 1px solid #24344d; margin: 28px 0;">

			<p>
				<b>方法一（未採用）</b>的所有分析亦以 R 語言完成，使用套件 glmnet（Lasso）、robustbase（穩健迴歸）、
				ggplot2、ggrepel 與 patchwork（繪圖）。下載下面兩個檔案放在同一個資料夾，
				在 RStudio 將工作目錄設為該資料夾後執行，即可重現方法一結果與比較圖。
			</p>
			<div class="downloads">
				<a class="btn" href="salary_4models.R" download>下載方法一 R 程式（salary_4models.R）</a>
				<a class="btn" href="players_2026.csv" download>下載方法一資料（players_2026.csv）</a>
			</div>
			<p class="note">
				方法一需要先安裝套件：install.packages(c("glmnet", "robustbase", "ggplot2", "ggrepel", "patchwork"))
			</p>
			{rcode}
			<a class="back-top" href="#sec-top">↑ 回到目錄</a>
		</section>

		<!-- ===== 補充資料：Python 交叉檢核 ===== -->
		<section class="supplement" id="sec-python">
			<h3>Python 交叉檢核：重算 R 的結果</h3>
			<p>
				為了確認 R 的結果沒有算錯，我們另外用 Python 寫了 <code>cross_check.py</code>，
				從原始資料重新計算兩種方法，再和 R 的結果逐項比對。共比對 98 項，包含模型誤差、迴歸係數、t 值、R² 與 Smearing 修正係數，<b>98 項全部一致</b>。
			</p>
			<details class="fold" id="python-fold">
			<summary></summary>
			<table>
				<tr><th>驗證方式</th><th>模型</th><th>RMSE（log）<br>R</th><th>RMSE（log）<br>Python</th><th>平均誤差（萬）<br>R</th><th>平均誤差（萬）<br>Python</th></tr>
				<tr><td rowspan="4">方法一<br>14 人留一驗證</td><td>常數模型</td><td>0.502</td><td>0.502</td><td>402.3</td><td>402.3</td></tr>
				<tr><td>簡單迴歸</td><td>0.486</td><td>0.486</td><td>369.8</td><td>369.8</td></tr>
				<tr><td>Lasso</td><td>0.502</td><td>0.502</td><td>402.3</td><td>402.3</td></tr>
				<tr><td>KNN</td><td>0.548</td><td>0.548</td><td>463.4</td><td>463.4</td></tr>
				<tr><td rowspan="5">方法二<br>1993 年十折驗證</td><td>常數模型</td><td>1.186</td><td>1.186</td><td>104.5</td><td>104.5</td></tr>
				<tr><td>簡單迴歸</td><td>0.781</td><td>0.781</td><td>76.3</td><td>76.3</td></tr>
				<tr><td>優化 OLS</td><td>0.667</td><td>0.667</td><td>65.6</td><td>65.6</td></tr>
				<tr><td>優化 Gamma 迴歸</td><td>0.668</td><td>0.668</td><td>63.1</td><td>63.1</td></tr>
				<tr><td>集成模型</td><td>0.667</td><td>0.667</td><td>64.0</td><td>64.0</td></tr>
				<tr><td rowspan="6">方法二<br>2026 年 13 人</td><td>常數模型</td><td>0.428</td><td>0.428</td><td>385.6</td><td>385.6</td></tr>
				<tr><td>簡單迴歸</td><td>0.592</td><td>0.592</td><td>589.4</td><td>589.4</td></tr>
				<tr><td>優化 OLS</td><td>0.411</td><td>0.411</td><td>376.5</td><td>376.4</td></tr>
				<tr><td>優化 Gamma 迴歸</td><td>0.449</td><td>0.449</td><td>415.7</td><td>415.7</td></tr>
				<tr><td>集成模型</td><td>0.427</td><td>0.427</td><td>396.1</td><td>396.0</td></tr>
				<tr><td>集成模型＋自由球員校準</td><td>0.450</td><td>0.450</td><td>412.8</td><td>412.8</td></tr>
			</table>
			<p class="note">平均誤差為平均絕對誤差，單位是萬美元。</p>
			<ul>
				<li><b>怎樣算一致</b>：一般項目的差異在百萬分之一以內。Gamma 迴歸、含 Gamma 的集成模型與 2026 年預測放寬到千分之二，因為 R 的 Gamma 迴歸預設較早停止計算，而 <code>1001.R</code> 手動輸入的 2026 年球員數據只取到小數第 4 位。</li>
				<li><b>換分組再驗證</b>：十折交叉驗證另外換 20 組隨機分組重跑，集成模型的 RMSE(log) 為 0.674～0.684，比原本分組的 0.667 略高，但每次都低於簡單迴歸的 0.777～0.788，結論不變。</li>
				<li><b>沒有重算的部分</b>：方法一的穩健迴歸使用 R 套件 robustbase 的 MM 估計，未納入這次檢核。</li>
			</ul>
			<div class="downloads">
				<a class="btn" href="cross_check.py" download>下載 Python 程式（cross_check.py）</a>
				<a class="btn" href="cross_check_results.csv" download>下載 98 項比對結果（CSV）</a>
				<a class="btn" href="r_reference.csv" download>下載 R 結果（r_reference.csv）</a>
				<a class="btn" href="cv_folds_1993.csv" download>下載十折分組（cv_folds_1993.csv）</a>
				<a class="btn" href="export_r_results.R" download>下載 R 匯出程式（export_r_results.R）</a>
			</div>
			<p class="note">
				執行方式：把 cross_check.py、r_reference.csv、cv_folds_1993.csv 與上方的 mlb1.new.xlsx、players_2026.csv 放在同一個資料夾，
				安裝套件 pip install numpy pandas openpyxl scikit-learn 後，執行 python cross_check.py。
			</p>
			{pycode}
			{pyout}
			</details>
			<a class="back-top" href="#sec-top">↑ 回到目錄</a>
		</section>
		<script>
			// 從目錄點「Python 交叉檢核」時，自動展開該區塊
			function openPython() {
				if (location.hash === "#sec-python") document.getElementById("python-fold").open = true;
			}
			window.addEventListener("hashchange", openPython);
			document.querySelector('.toc a[href="#sec-python"]').addEventListener("click", function () {
				document.getElementById("python-fold").open = true;
			});
			openPython();
		</script>
	</main>"""

FIGURE = """			<div class="figure">
				<img src="compare_4models.png" alt="四模型實際薪資與 LOOCV 預測薪資比較圖">
				<p class="note">虛線代表完美預測；點離虛線越遠，誤差越大。</p>
			</div>"""

FIGURE2 = """			<div class="figure" style="margin-top: 20px;">
				<img src="compare_method2.png" alt="方法二 1993 大樣本 10-Fold CV 與 2026 跨期樣本外預測比較圖">
				<p class="note">上排：1993 年 353 位球員 10-Fold CV 預測結果；下排：2026 年 13 位樣本外球員跨期預測結果。虛線代表完美預測，點越靠近虛線誤差越小。</p>
			</div>"""

PLACEHOLDER = """	<main>
		<h2>{title}</h2>
		<p class="placeholder">此頁面建置中，敬請期待。</p>
	</main>"""


def r_code_block(filename="salary_4models.R", summary_text="點我展開方法一完整 R 程式碼（salary_4models.R）"):
	"""讀取同資料夾的 R 程式，做成可展開的程式碼區塊；檔案不在就不顯示。"""
	r_path = os.path.join(BASE_DIR, filename)
	if not os.path.isfile(r_path):
		return f'<p class="note">（找不到 {filename}，請把它放在和 build_site.py 同一個資料夾。）</p>'
	with open(r_path, encoding="utf-8") as f:
		code = html.escape(f.read())
	return ('<details>\n\t\t\t\t<summary>' + summary_text + '</summary>\n'
			'\t\t\t\t<pre><code>' + code + '</code></pre>\n\t\t\t</details>')


def build_page(path):
	"""依網址回傳 (狀態碼, HTML)。"""
	if path in ("/", "/index.html"):
		path = "/index.html"
	names = {"/" + url: text for url, text in NAV_ITEMS}
	if path not in names:
		return 404, None

	title = names[path]
	nav = "".join(
		'<a href="{0}"{1}>{2}</a>'.format(url, ' class="active"' if "/" + url == path else "", text)
		for url, text in NAV_ITEMS
	)

	if path == "/methodology.html":
		has_fig = os.path.exists(os.path.join(BASE_DIR, "compare_4models.png"))
		has_fig2 = os.path.exists(os.path.join(BASE_DIR, "compare_method2.png"))
		body = METHODOLOGY.replace("{figure}", FIGURE if has_fig else "")
		body = body.replace("{figure2}", FIGURE2 if has_fig2 else "")
		body = body.replace("{rcode}", r_code_block("salary_4models.R", "點我展開方法一完整 R 程式碼（salary_4models.R）"))
		body = body.replace("{rcode2}", r_code_block("1001.R", "點我展開方法二完整 R 程式碼（1001.R）"))
		body = body.replace("{pycode}", r_code_block("cross_check.py", "點我展開完整 Python 程式碼（cross_check.py）"))
		body = body.replace("{pyout}", r_code_block("cross_check_output.txt", "點我展開程式執行結果"))
	elif path in ("/index.html", "/predictor.html", "/analytics.html", "/players.html"):
		page_path = os.path.join(BASE_DIR, path.lstrip("/"))
		if os.path.isfile(page_path):
			with open(page_path, encoding="utf-8") as f:
				return 200, f.read()
		body = PLACEHOLDER.format(title=title)
	else:
		body = PLACEHOLDER.format(title=title)

	return 200, LAYOUT.format(title=title, nav=nav, body=body)


class MLBPageHandler(BaseHTTPRequestHandler):
	def send(self, status, content, content_type):
		self.send_response(status)
		self.send_header("Content-Type", content_type)
		self.send_header("Content-Length", str(len(content)))
		self.end_headers()
		self.wfile.write(content)

	def do_GET(self):
		path = self.path.split("?")[0]

		# 圖片：只提供和程式同資料夾的 .png 檔
		if path.endswith(".png") and "/" not in path[1:]:
			file_path = os.path.join(BASE_DIR, path[1:])
			if os.path.isfile(file_path):
				with open(file_path, "rb") as f:
					self.send(200, f.read(), "image/png")
				return

		# R 程式與資料：只提供同資料夾的 .R / .csv / .xlsx 檔
		if path.endswith((".R", ".csv", ".py")) and "/" not in path[1:]:
			file_path = os.path.join(BASE_DIR, path[1:])
			if os.path.isfile(file_path):
				with open(file_path, "rb") as f:
					self.send(200, f.read(), "text/plain; charset=utf-8")
				return

		if path.endswith(".xlsx") and "/" not in path[1:]:
			file_path = os.path.join(BASE_DIR, path[1:])
			if os.path.isfile(file_path):
				with open(file_path, "rb") as f:
					self.send(200, f.read(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
				return

		status, page_html = build_page(path)
		if page_html is None:
			self.send(404, "找不到這個頁面".encode("utf-8"), "text/plain; charset=utf-8")
		else:
			self.send(status, page_html.encode("utf-8"), "text/html; charset=utf-8")


if __name__ == "__main__":
	# 執行 python build_site.py：把每一頁輸出成 .html 檔（給 GitHub Pages 用）
	for url, _ in NAV_ITEMS:
		if url in ("index.html", "predictor.html", "analytics.html", "players.html") and os.path.isfile(os.path.join(BASE_DIR, url)):
			print(f"已保留獨立互動頁：{url}")
			continue
		status, page_html = build_page("/" + url)
		if status == 200:
			with open(os.path.join(BASE_DIR, url), "w", encoding="utf-8") as f:
				f.write(page_html)
			print(f"已建立：{url}")

	print("網站頁面建立完成！")
