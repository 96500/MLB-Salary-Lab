import os
from http.server import BaseHTTPRequestHandler, HTTPServer

# 圖檔和這個 .py 放在同一個資料夾即可（例如 compare_4models.png）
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
	("analytics.html", "薪資分析"),
	("players.html", "球員資料"),
	("predictor.html", "薪資預測"),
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
			本研究比較兩種分析方法。方法一是初步嘗試，因預測力不足而未採用；
			方法二是改良後的最終方法。以下依序說明兩者的做法、結果與取捨。
		</p>

		<!-- ===== 方法一：未採用 ===== -->
		<section class="method rejected">
			<h3>方法一：四種迴歸模型比較 <span class="tag grey">未採用</span></h3>

			<h4>資料</h4>
			<p>
				只使用 2026 年資料，共 14 位 MLB 球員。應變數為薪資取對數 log(salary)，
				解釋變數包含年資、每年出賽數、打擊率、每年全壘打、每年打點等，
				並由原始數據自行計算每年平均與長打率。
			</p>

			<h4>做法</h4>
			<p>比較四個模型，並以「全部猜平均」的常數模型（Null）作為最低標準：</p>
			<ol>
				<li><b>簡單回歸（OLS）</b>：log(salary) ~ years + gamesyr + bavg + hrunsyr + rbisyr</li>
				<li><b>Lasso</b>：放入 22 個候選變數，讓模型自動挑選</li>
				<li><b>穩健回歸（MM 估計）</b>：降低離群球員對係數的影響</li>
				<li><b>KNN 回歸</b>：找最相似的 k 位球員，取其薪資平均</li>
			</ol>
			<p>
				評估方式為留一交叉驗證（LOOCV）：每次拿掉一位球員，用其餘 13 位訓練模型後預測他。
				Lasso 的 λ 與 KNN 的 k 都在訓練資料內部再做一次 LOOCV 挑選（巢狀交叉驗證），避免偷看答案。
			</p>

			<h4>結果（越小越好）</h4>
			<table>
				<tr><th>模型</th><th>RMSE（log）</th><th>平均絕對誤差（萬美元）</th><th>中位數誤差（萬美元）</th></tr>
				<tr class="baseline"><td>Null（全部猜平均）</td><td>0.502</td><td>402.3</td><td>317.0</td></tr>
				<tr class="best"><td>OLS</td><td>0.486</td><td>369.8</td><td>311.5</td></tr>
				<tr><td>Lasso</td><td>0.502</td><td>402.3</td><td>317.0</td></tr>
				<tr><td>穩健回歸</td><td>0.491</td><td>369.2</td><td>309.1</td></tr>
				<tr><td>KNN（k = 4）</td><td>0.548</td><td>463.4</td><td>351.3</td></tr>
			</table>
			<p class="note">黃色為 RMSE 最低的模型；灰色為對照用的常數模型。</p>
			{figure}

			<h4>為什麼不採用</h4>
			<ul>
				<li><b>預測力幾乎等於亂猜平均</b>：表現最好的 OLS，RMSE 只比常數模型低約 3%，平均仍差將近 370 萬美元。</li>
				<li><b>Lasso 把所有變數都刪掉了</b>：交叉驗證認為沒有任何變數值得保留，結果和常數模型完全相同。</li>
				<li><b>KNN 比亂猜還差</b>：14 位球員太少，「最相似的球員」其實並不相似。</li>
				<li><b>係數不可信</b>：OLS 中只有年資顯著，而且方向為負（年資越高薪水越低），與常理不符；其餘變數都不顯著。</li>
				<li><b>根本原因是樣本太小</b>：14 筆資料要估計 5 個以上的參數，模型很容易只是在配合雜訊。</li>
			</ul>
		</section>

		<!-- ===== 方法二：最終採用（由組員填入）===== -->
		<section class="method">
			<h3>方法二：（方法名稱） <span class="tag">最終採用</span></h3>
			<h4>做法</h4>
			<p>（說明改良後的方法，以及它如何解決方法一的問題。）</p>
			<h4>結果</h4>
			<p>（放入與方法一相同指標的比較，方便對照。）</p>
		</section>
	</main>"""

FIGURE = """			<div class="figure">
				<img src="compare_4models.png" alt="四模型實際薪資與 LOOCV 預測薪資比較圖">
				<p class="note">虛線代表完美預測；點離虛線越遠，誤差越大。</p>
			</div>"""

PLACEHOLDER = """	<main>
		<h2>{title}</h2>
		<p class="placeholder">此頁面建置中，敬請期待。</p>
	</main>"""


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

	if path == "/index.html":
		body = HOME
	elif path == "/methodology.html":
		has_fig = os.path.exists(os.path.join(BASE_DIR, "compare_4models.png"))
		body = METHODOLOGY.replace("{figure}", FIGURE if has_fig else "")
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

		status, html = build_page(path)
		if html is None:
			self.send(404, "找不到這個頁面".encode("utf-8"), "text/plain; charset=utf-8")
		else:
			self.send(status, html.encode("utf-8"), "text/html; charset=utf-8")


if __name__ == "__main__":
    pages = [
        "/index.html",
        "/analytics.html",
        "/players.html",
        "/predictor.html",
        "/methodology.html",
    ]

    for path in pages:
        status, html = build_page(path)
        if status == 200:
            filename = path.lstrip("/")
            with open(os.path.join(BASE_DIR, filename), "w", encoding="utf-8") as f:
                f.write(html)
            print(f"已建立：{filename}")

    print("網站頁面建立完成！")
