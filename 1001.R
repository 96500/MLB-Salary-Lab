library(readxl)

# ==============================================================================
# 1. 常數設定（AP 2026 / 1993 開季薪資與 MLB 2026 最低年薪）
# ==============================================================================
AVG_SAL_1993 <- 1076089
AVG_SAL_2026 <- 5340000
MIN_SAL_2026 <- 780000
MULT_AP      <- AVG_SAL_2026 / AVG_SAL_1993  # 約 4.9624 倍

POS_COLS <- c("frstbase", "scndbase", "shrtstop", "thrdbase", "outfield")

# ==============================================================================
# 2. 讀取 1993 訓練資料與防呆清理
# ==============================================================================
df_raw <- read_excel("data/mlb1.new.xlsx", col_names = FALSE, na = ".")
colnames(df_raw) <- c(
  "salary","teamsal","nl","years","games","atbats","runs","hits",
  "doubles","triples","hruns","rbis","bavg","bb","so","sbases",
  "fldperc","frstbase","scndbase","shrtstop","thrdbase","outfield",
  "catcher","yrsallst","hispan","black","whitepop","blackpop",
  "hisppop","pcinc","gamesyr","hrunsyr","atbatsyr","allstar",
  "slugavg","rbisyr","sbasesyr","runsyr","percwhte","percblck",
  "perchisp","blckpb","hispph","whtepw","blckph","hisppb","lsalary"
)

# 強制轉數值，避免 Excel 混雜字元造成錯誤
num_raw_cols <- c(
  "salary","years","games","atbats","hits","doubles","triples","hruns",
  "rbis","bavg","bb","sbases","gamesyr","hrunsyr","atbatsyr","allstar",
  "slugavg","rbisyr","sbasesyr","yrsallst","lsalary", POS_COLS
)
for (col in num_raw_cols) {
  df_raw[[col]] <- suppressWarnings(as.numeric(df_raw[[col]]))
}

# 過濾無效列（薪資、年資、打數必須 > 0）
valid_idx <- with(df_raw,
                  !is.na(salary) & salary > 0 &
                    !is.na(years)  & years > 0 &
                    !is.na(atbats) & atbats > 0 &
                    !is.na(games)  & games > 0 &
                    !is.na(hits)   & !is.na(doubles) & !is.na(triples) &
                    !is.na(hruns)  & !is.na(bb) & !is.na(sbases)
)
df_train <- df_raw[valid_idx, ]

# 確認 allstar 單位為 0~100（若原始為 0~1 小數則自動轉為百分比）
if (max(df_train$allstar, na.rm = TRUE) <= 1.01) {
  df_train$allstar <- df_train$allstar * 100
}
df_train$allstar[is.na(df_train$allstar)] <- ifelse(
  !is.na(df_train$yrsallst[is.na(df_train$allstar)]),
  (df_train$yrsallst[is.na(df_train$allstar)] / df_train$years[is.na(df_train$allstar)]) * 100,
  0
)
df_train$lsalary <- log(df_train$salary)

# 訓練集特徵工程（與預測端共用邏輯）
df_train$years_cap   <- pmin(df_train$years, 16)
df_train$fa_eligible <- as.numeric(df_train$years >= 6)
df_train$post_fa_yrs <- pmax(df_train$years_cap - 6, 0)
df_train$gamesyr     <- df_train$games / df_train$years
df_train$sbasesyr    <- df_train$sbases / df_train$years
df_train$bbyr        <- df_train$bb / df_train$years
df_train$obp_approx  <- (df_train$hits + df_train$bb) / (df_train$atbats + df_train$bb)
df_train$slg_exact   <- (df_train$hits + df_train$doubles +
                           2 * df_train$triples + 3 * df_train$hruns) / df_train$atbats
df_train$iso         <- pmax(df_train$slg_exact - (df_train$hits / df_train$atbats), 0)

# 清理訓練集剩餘 NA，確保 OLS 與 Gamma 使用完全相同樣本
model_cols_needed <- c(
  "salary", "lsalary", "years", "years_cap", "fa_eligible", "post_fa_yrs",
  "gamesyr", "bavg", "slugavg", "hrunsyr", "rbisyr", "obp_approx", "iso",
  "sbasesyr", "bbyr", "allstar", POS_COLS
)
df_train <- df_train[complete.cases(df_train[, model_cols_needed]), ]

# 儲存訓練集基準統計值（供簡易模式與缺值預設使用）
AVG_AB_PER_GAME <- mean(df_train$atbats / df_train$games, na.rm = TRUE)
AVG_POS         <- colMeans(df_train[, POS_COLS], na.rm = TRUE)
AVG_DEFAULTS    <- list(
  years      = mean(df_train$years,      na.rm = TRUE),
  gamesyr    = mean(df_train$gamesyr,    na.rm = TRUE),
  bavg       = mean(df_train$bavg,       na.rm = TRUE) / 1000,
  slugavg    = mean(df_train$slugavg,    na.rm = TRUE) / 100,
  obp_approx = mean(df_train$obp_approx, na.rm = TRUE),
  iso        = mean(df_train$iso,        na.rm = TRUE),
  bbyr       = mean(df_train$bbyr,       na.rm = TRUE),
  sbasesyr   = mean(df_train$sbasesyr,   na.rm = TRUE),
  allstar    = mean(df_train$allstar,    na.rm = TRUE)
)

# ==============================================================================
# 3. 模型建立：基準 OLS vs. 優化 OLS v2 vs. 優化 Gamma GLM v2
# ==============================================================================
fml_base <- lsalary ~ years + gamesyr + bavg + hrunsyr + rbisyr

fml_v2_ols <- lsalary ~ years_cap + fa_eligible + post_fa_yrs +
  gamesyr + obp_approx + iso + sbasesyr + allstar +
  frstbase + scndbase + shrtstop + thrdbase + outfield

fml_v2_gamma <- salary ~ years_cap + fa_eligible + post_fa_yrs +
  gamesyr + obp_approx + iso + sbasesyr + allstar +
  frstbase + scndbase + shrtstop + thrdbase + outfield

model_base   <- lm(fml_base, data = df_train)
model_ols_v2 <- lm(fml_v2_ols, data = df_train)

# Gamma GLM (log link)：直接建模原始金額期望值 E[Y|X]，免 Smearing 修正
model_gamma_v2 <- tryCatch(
  glm(fml_v2_gamma, family = Gamma(link = "log"),
      data = df_train, start = coef(model_ols_v2),
      control = list(maxit = 100)),
  error = function(e) {
    glm(fml_v2_gamma, family = Gamma(link = "log"),
        data = df_train, control = list(maxit = 100))
  }
)

smear_base   <- mean(exp(residuals(model_base)),   na.rm = TRUE)
smear_ols_v2 <- mean(exp(residuals(model_ols_v2)), na.rm = TRUE)

cat("=== 優化版 OLS v2 摘要 ===\n")
print(summary(model_ols_v2))

if (requireNamespace("car", quietly = TRUE)) {
  cat("\n=== 多重共線性檢驗 (VIF) ===\n")
  print(round(car::vif(model_ols_v2), 2))
}

# ==============================================================================
# 4. 評估指標函式與 1993 訓練集 10-Fold 交叉驗證（無資料洩漏）
# ==============================================================================
calc_metrics <- function(actual, pred, label) {
  err <- pred - actual
  ape <- abs(err / actual) * 100
  data.frame(
    Model = label,
    MAE   = round(mean(abs(err), na.rm = TRUE), 0),
    RMSE  = round(sqrt(mean(err^2, na.rm = TRUE)), 0),
    MAPE  = round(mean(ape, na.rm = TRUE), 1),
    MdAPE = round(median(ape, na.rm = TRUE), 1)
  )
}

set.seed(42)
k <- 10
folds <- sample(rep(seq_len(k), length.out = nrow(df_train)))
cv_base <- cv_ols <- cv_gam <- numeric(nrow(df_train))

for (f in seq_len(k)) {
  tr <- df_train[folds != f, ]
  va <- df_train[folds == f, ]
  
  mb <- lm(fml_base, data = tr)
  mo <- lm(fml_v2_ols, data = tr)
  mg <- tryCatch(
    glm(fml_v2_gamma, family = Gamma(link = "log"), data = tr,
        start = coef(mo), control = list(maxit = 100)),
    error = function(e) {
      glm(fml_v2_gamma, family = Gamma(link = "log"), data = tr,
          control = list(maxit = 100))
    }
  )
  
  sb <- mean(exp(residuals(mb)), na.rm = TRUE)
  so <- mean(exp(residuals(mo)), na.rm = TRUE)
  
  cv_base[folds == f] <- exp(predict(mb, newdata = va)) * sb
  cv_ols[folds == f]  <- exp(predict(mo, newdata = va)) * so
  cv_gam[folds == f]  <- predict(mg, newdata = va, type = "response")
}
cv_ens <- 0.5 * (cv_ols + cv_gam)

cat("\n=== 1993 訓練集 10-Fold CV 表現（1993 年幣值）===\n")
print(rbind(
  calc_metrics(df_train$salary, cv_base, "Base (5變數 + Smearing)"),
  calc_metrics(df_train$salary, cv_ols,  "OLS v2 (效率指標 + FA門檻 + Smearing)"),
  calc_metrics(df_train$salary, cv_gam,  "Gamma GLM v2 (免 Smearing)"),
  calc_metrics(df_train$salary, cv_ens,  "Ensemble v2 (OLS + Gamma 平均)")
))

# ==============================================================================
# 5. 2026 年 13 位樣本外驗證與自由球員市場截距校準（LOOCV）
# ==============================================================================
players_2026 <- data.frame(
  name     = c("Seiya Suzuki","Jake Bauers","Luis Arraez","Ha-Seong Kim",
               "Alec Bohm","Gary Sanchez","Ty France","Gleyber Torres",
               "Ramon Laureano","Mauricio Dubon","Jazz Chisholm Jr.",
               "Paul Goldschmidt","Daulton Varsho"),
  actual   = c(22000000,14500000,15000000,5000000,10000000,6500000,
               7500000,12000000,10000000,10000000,17250000,8000000,12000000),
  years    = c(5,7,8,6,7,12,8,9,9,8,7,16,7),
  gamesyr  = c(675/5, 757/7, 123.875, 106.5, 124.8571, 78.75, 121.625,
               125.4444, 88.3333, 102.125, 102.2857, 136.1875, 112.5714),
  bavg     = c(683/2540, 487/2181, 0.3159, 0.2336, 0.2735, 0.2234, 0.2667,
               0.2635, 0.2498, 0.2613, 0.2446, 0.2863, 0.2255) * 1000,
  slugavg  = c(1200/2540, 853/2181, 0.4143, 0.3615, 0.4096, 0.4584, 0.4136,
               0.4272, 0.4399, 0.3794, 0.4438, 0.5013, 0.4161) * 100,
  # 僅 Suzuki 與 Bauers 已有完整精確打數，其餘先用 NA 由場數推估（若有精確值可填入）
  atbats   = c(2540, 2181, NA, NA, NA, NA, NA, NA, NA, NA, NA, NA, NA),
  hits     = c(683,  487,  NA, NA, NA, NA, NA, NA, NA, NA, NA, NA, NA),
  hrunsyr  = c(113/5, 84/7, 5.25, 8.6667, 12.1429, 16.75, 12.75, 18,
               12.5556, 6.375, 18.1429, 24.375, 15.8571),
  rbisyr   = c(382/5, 297/7, 46.5, 37.6667, 69, 45.5833, 54.5, 61.4444,
               38.7778, 34.125, 51.8571, 80.25, 47.8571),
  sbasesyr = c(39/5, 50/7, 5.125, 14.3333, 2.8571, 0.5, 0.5, 6.3333,
               8.7778, 4, 24.4286, 10.9375, 9.2857),
  bb       = c(316,321,264,238,237,358,241,475,222,136,253,1115,237),
  allstar  = c(0,0,0.5,0,0.1429,0.1667,0.125,0.3333,0,0,0.2857,0.4375,0) * 100,
  frstbase = c(0,1,0,0,0,0,1,0,0,0,0,1,0),
  scndbase = c(0,0,1,0,0,0,0,1,0,0,1,0,0),
  shrtstop = c(0,0,0,1,0,0,0,0,0,0,0,0,0),
  thrdbase = c(0,0,0,0,1,0,0,0,0,0,0,0,0),
  outfield = c(1,0,0,0,0,0,0,0,1,1,0,0,1)
)

# 轉換為優化模型特徵
players_2026$years_cap   <- pmin(players_2026$years, 16)
players_2026$fa_eligible <- as.numeric(players_2026$years >= 6)
players_2026$post_fa_yrs <- pmax(players_2026$years_cap - 6, 0)
players_2026$bbyr        <- players_2026$bb / players_2026$years

atbatsyr_use <- ifelse(
  !is.na(players_2026$atbats),
  players_2026$atbats / players_2026$years,
  players_2026$gamesyr * AVG_AB_PER_GAME
)
hitsyr_use <- ifelse(
  !is.na(players_2026$hits),
  players_2026$hits / players_2026$years,
  (players_2026$bavg / 1000) * atbatsyr_use
)
players_2026$obp_approx <- pmin(pmax((hitsyr_use + players_2026$bbyr) / (atbatsyr_use + players_2026$bbyr), 0), 1)
players_2026$iso        <- pmax((players_2026$slugavg / 100) - (players_2026$bavg / 1000), 0)

# 計算未校準 2026 基準預測值
players_2026$pred_base_smear <- pmax(exp(predict(model_base,   newdata = players_2026)) * smear_base   * MULT_AP, MIN_SAL_2026)
players_2026$pred_ols_v2     <- pmax(exp(predict(model_ols_v2, newdata = players_2026)) * smear_ols_v2 * MULT_AP, MIN_SAL_2026)
players_2026$pred_gamma_v2   <- pmax(predict(model_gamma_v2,   newdata = players_2026, type = "response") * MULT_AP, MIN_SAL_2026)
players_2026$pred_ens_raw    <- 0.5 * (players_2026$pred_ols_v2 + players_2026$pred_gamma_v2)

# 自由球員市場截距校準（LOOCV 評估；另保留全域倍率供外部新球員使用）
log_resid_ens <- log(players_2026$actual) - log(players_2026$pred_ens_raw)
players_2026$pred_ens_fa_loocv <- sapply(seq_len(nrow(players_2026)), function(i) {
  fa_shift <- mean(log_resid_ens[-i])
  max(players_2026$pred_ens_raw[i] * exp(fa_shift), MIN_SAL_2026)
})
FA_MULT_GLOBAL <- exp(mean(log_resid_ens))

cat("\n=== 2026 年 13 位球員預測誤差對比 ===\n")
print(rbind(
  calc_metrics(players_2026$actual, players_2026$pred_base_smear,  "Base (含 Smearing)"),
  calc_metrics(players_2026$actual, players_2026$pred_ols_v2,      "OLS v2 (未套 FA 校準)"),
  calc_metrics(players_2026$actual, players_2026$pred_gamma_v2,    "Gamma GLM v2 (未套 FA 校準)"),
  calc_metrics(players_2026$actual, players_2026$pred_ens_raw,     "Ensemble v2 (未套 FA 校準)"),
  calc_metrics(players_2026$actual, players_2026$pred_ens_fa_loocv,"Ensemble v2 + FA 校準 (LOOCV)")
))
cat("FA 市場全域校準倍率 (FA_MULT_GLOBAL):", round(FA_MULT_GLOBAL, 4), "\n")

cat("\n=== 個別球員預測明細（重點檢視 Seiya Suzuki & Jake Bauers）===\n")
out_cols <- players_2026[, c("name", "actual", "pred_base_smear", "pred_ens_raw", "pred_ens_fa_loocv")]
out_cols[, -1] <- round(out_cols[, -1], 0)
print(out_cols)

# ==============================================================================
# 6. 使用者專用：彈性預測函式（支援「完整原始數據」與「簡易率值」雙模式）
# ==============================================================================
parse_pos <- function(pos_input) {
  key <- tolower(trimws(as.character(pos_input)))
  pos_vec <- if (nzchar(key)) {
    switch(
      key,
      "frstbase" = , "1b" = , "first"     = c(1, 0, 0, 0, 0),
      "scndbase" = , "2b" = , "second"    = c(0, 1, 0, 0, 0),
      "shrtstop" = , "ss" = , "shortstop" = c(0, 0, 1, 0, 0),
      "thrdbase" = , "3b" = , "third"     = c(0, 0, 0, 1, 0),
      "outfield" = , "of" = , "lf" = , "cf" = , "rf" = c(0, 0, 0, 0, 1),
      "catcher"  = , "c"  = c(0, 0, 0, 0, 0),
      "dh"       = c(1, 0, 0, 0, 0),
      NULL
    )
  } else {
    NULL
  }
  note <- NULL
  if (key == "dh") {
    note <- "1993 國聯無 DH，暫以接近進攻定位的一壘 (1B) 基準估算。"
  }
  if (is.null(pos_vec)) {
    pos_vec <- as.numeric(AVG_POS)
    if (nzchar(key) && key != "unknown") {
      note <- paste0("無法辨識守備位置「", pos_input, "」，已改用聯盟平均守位比例。")
    }
  }
  list(vec = setNames(pos_vec, POS_COLS), note = note)
}

predict_salary_2026 <- function(
    name        = "未命名球員",
    years       = AVG_DEFAULTS$years,
    # --- 模式 A：完整生涯累計數據（填入這組會自動算出最精準的 OBP / SLG / ISO）---
    games       = NULL,
    atbats      = NULL,
    hits        = NULL,
    doubles     = NULL,
    triples     = NULL,
    hruns       = NULL,
    bb          = NULL,
    sbases      = NULL,
    yrsallst    = NULL,
    # --- 模式 B：簡易年均與率值（未填模式 A 時自動啟用）---
    gamesyr     = AVG_DEFAULTS$gamesyr,
    atbatsyr    = NULL,
    bavg        = AVG_DEFAULTS$bavg,     # 支援 0.270 或 270
    slugavg     = AVG_DEFAULTS$slugavg,  # 支援 0.450 或 45 或 450
    bbyr        = AVG_DEFAULTS$bbyr,     # 生涯年均保送
    sbasesyr    = AVG_DEFAULTS$sbasesyr,
    allstar     = AVG_DEFAULTS$allstar,  # 支援小數 (<1 如 0.25) 或百分比 (1~100 如 25)
    # --- 守位與市場參數 ---
    pos         = "unknown",             # 1B / 2B / SS / 3B / OF / C / DH / unknown
    market_mode = c("auto", "fa", "league"),
    model_type  = c("ensemble", "ols", "gamma"),
    verbose     = TRUE
) {
  market_mode <- match.arg(market_mode)
  model_type  <- match.arg(model_type)
  notes <- character(0)
  
  if (is.na(years) || years <= 0) {
    stop("years（大聯盟年資）必須大於 0。")
  }
  
  # 計算出賽 / 盜壘 / 全明星比例
  g_yr  <- if (!is.null(games))    games / years              else gamesyr
  sb_yr <- if (!is.null(sbases))   sbases / years             else sbasesyr
  as_pct <- if (!is.null(yrsallst)) {
    (yrsallst / years) * 100
  } else {
    if (allstar > 0 && allstar < 1) allstar * 100 else allstar
  }
  as_pct <- min(max(as_pct, 0), 100)
  
  # 判斷使用完整累計模式或簡易率值模式
  use_raw <- all(!sapply(list(atbats, hits, doubles, triples, hruns, bb), is.null))
  if (use_raw) {
    if (atbats <= 0) stop("atbats（打數）必須大於 0。")
    avg_val <- hits / atbats
    slg_val <- (hits + doubles + 2 * triples + 3 * hruns) / atbats
    obp_val <- (hits + bb) / (atbats + bb)
    iso_val <- slg_val - avg_val
    bb_yr   <- bb / years
    input_mode <- "完整累計數據（精算模式）"
  } else {
    avg_val <- if (bavg >= 1) bavg / 1000 else bavg
    slg_val <- if (slugavg >= 100) {
      slugavg / 1000
    } else if (slugavg >= 2) {
      slugavg / 100
    } else {
      slugavg
    }
    bb_yr <- if (!is.null(bb)) bb / years else bbyr
    ab_yr <- if (!is.null(atbatsyr)) {
      atbatsyr
    } else if (!is.null(atbats)) {
      atbats / years
    } else {
      g_yr * AVG_AB_PER_GAME
    }
    hits_yr <- avg_val * ab_yr
    obp_val <- (hits_yr + bb_yr) / (ab_yr + bb_yr)
    iso_val <- slg_val - avg_val
    input_mode <- "簡易率值數據（推估模式）"
  }
  
  if (iso_val < 0) {
    notes <- c(notes, "長打率 (SLG) 小於打擊率 (AVG)，已將純長打力 ISO 下修至 0。")
    iso_val <- 0
  }
  obp_val <- min(max(obp_val, 0), 1)
  iso_val <- min(max(iso_val, 0), 1.5)
  
  if (years > 16) {
    notes <- c(notes, "年資超過 16 年，已以 years_cap = 16 防範極端外插。")
  }
  if (avg_val < 0.200 || avg_val > 0.350) {
    notes <- c(notes, sprintf("打擊率 %.3f 偏離 1993 樣本常態區間，預測不確定性較高。", avg_val))
  }
  
  pos_info <- parse_pos(pos)
  if (!is.null(pos_info$note)) notes <- c(notes, pos_info$note)
  p <- pos_info$vec
  
  y_cap <- min(max(years, 0), 16)
  nd <- data.frame(
    years_cap   = y_cap,
    fa_eligible = as.numeric(years >= 6),
    post_fa_yrs = max(y_cap - 6, 0),
    gamesyr     = g_yr,
    obp_approx  = obp_val,
    iso         = iso_val,
    sbasesyr    = sb_yr,
    allstar     = as_pct,
    frstbase    = p["frstbase"],
    scndbase    = p["scndbase"],
    shrtstop    = p["shrtstop"],
    thrdbase    = p["thrdbase"],
    outfield    = p["outfield"]
  )
  
  # 決定市場倍率模式
  if (market_mode == "fa") {
    fa_mult <- FA_MULT_GLOBAL
    mkt_lbl <- "自由球員市場校準 (FA)"
  } else if (market_mode == "league") {
    fa_mult <- 1
    mkt_lbl <- "全聯盟基準倍率 (AP 2026 / 1993)"
  } else {
    if (years >= 6) {
      fa_mult <- FA_MULT_GLOBAL
      mkt_lbl <- "自動判斷 → 自由球員市場校準 (年資 ≥ 6)"
    } else {
      fa_mult <- 1
      mkt_lbl <- "自動判斷 → 全聯盟基準倍率 (年資 < 6)"
    }
  }
  
  # 計算各模型預測值與 95% 預測區間
  ols_pred_mat <- predict(model_ols_v2, newdata = nd, interval = "prediction", level = 0.95)
  pred_ols_med <- max(exp(as.numeric(ols_pred_mat[1, "fit"])) * MULT_AP * fa_mult, MIN_SAL_2026)
  pred_ols_avg <- max(exp(as.numeric(ols_pred_mat[1, "fit"])) * smear_ols_v2 * MULT_AP * fa_mult, MIN_SAL_2026)
  pi95_low     <- max(exp(as.numeric(ols_pred_mat[1, "lwr"])) * MULT_AP * fa_mult, MIN_SAL_2026)
  pi95_high    <- max(exp(as.numeric(ols_pred_mat[1, "upr"])) * MULT_AP * fa_mult, MIN_SAL_2026)
  
  pred_gam_raw <- as.numeric(predict(model_gamma_v2, newdata = nd, type = "response"))
  pred_gam_avg <- if (is.finite(pred_gam_raw) && !is.na(pred_gam_raw)) {
    max(pred_gam_raw * MULT_AP * fa_mult, MIN_SAL_2026)
  } else {
    pred_ols_avg
  }
  
  pred_rec <- switch(
    model_type,
    "ols"      = pred_ols_avg,
    "gamma"    = pred_gam_avg,
    "ensemble" = 0.5 * (pred_ols_avg + pred_gam_avg)
  )
  if (pred_rec <= MIN_SAL_2026) {
    notes <- c(notes, sprintf("原始估值低於 2026 MLB 最低年薪，已自動夾擠至 $%s。",
                              format(MIN_SAL_2026, big.mark = ",")))
  }
  
  fmt_usd <- function(x) paste0("$", format(round(x, 0), big.mark = ","))
  
  if (verbose) {
    cat("\n=================================================\n")
    cat(" 球員：", name, "（", input_mode, "）\n", sep = "")
    cat(" 市場口徑：", mkt_lbl, "\n", sep = "")
    cat("-------------------------------------------------\n")
    cat(sprintf(" 衍生指標：年資 %g | 年均出賽 %.1f | AVG %.3f | OBP≈ %.3f | SLG %.3f | ISO %.3f | 年均盜壘 %.1f\n",
                years, g_yr, avg_val, obp_val, slg_val, iso_val, sb_yr))
    cat("-------------------------------------------------\n")
    cat(" 建議預估 2026 年薪 (", model_type, ")：", fmt_usd(pred_rec), "\n", sep = "")
    cat("   • OLS 中位數估值  ：", fmt_usd(pred_ols_med), "\n", sep = "")
    cat("   • OLS 平均數估值  ：", fmt_usd(pred_ols_avg), "\n", sep = "")
    cat("   • Gamma GLM 估值  ：", fmt_usd(pred_gam_avg), "\n", sep = "")
    cat("   • 95% 預測區間    ：", fmt_usd(pi95_low), " ~ ", fmt_usd(pi95_high), "\n", sep = "")
    if (length(notes) > 0) {
      cat("-------------------------------------------------\n")
      for (nt in notes) cat(" [提醒] ", nt, "\n", sep = "")
    }
    cat("=================================================\n")
  }
  
  invisible(list(
    name             = name,
    pred_recommended = pred_rec,
    pred_ols_median  = pred_ols_med,
    pred_ols_mean    = pred_ols_avg,
    pred_gamma_mean  = pred_gam_avg,
    pi95_low         = pi95_low,
    pi95_high        = pi95_high,
    fa_mult_used     = fa_mult,
    derived          = c(years = years, gamesyr = g_yr, bavg = avg_val,
                         obp_approx = obp_val, slugavg = slg_val,
                         iso = iso_val, sbasesyr = sb_yr, allstar_pct = as_pct)
  ))
}

# ==============================================================================
# 7. 互動式終端輸入介面（使用者直接打字輸入即可預測）
# ==============================================================================
interactive_predict <- function() {
  ask_num <- function(label, default_val, allow_null = FALSE) {
    def_txt <- if (allow_null && is.null(default_val)) "選填" else round(default_val, 3)
    raw <- trimws(readline(paste0(label, " [直接按 Enter = ", def_txt, "]: ")))
    if (!nzchar(raw)) return(default_val)
    val <- suppressWarnings(as.numeric(raw))
    if (is.na(val)) {
      cat("  → 格式無效，改用預設值。\n")
      return(default_val)
    }
    val
  }
  
  cat("\n=== MLB 2026 球員薪資互動預測工具 ===\n")
  nm <- trimws(readline("球員姓名: "))
  if (!nzchar(nm)) nm <- "測試球員"
  
  mode <- trimws(readline("輸入模式 (1 = 完整累計數據 [推薦], 2 = 簡易年均率值) [預設 1]: "))
  if (mode != "2") mode <- "1"
  
  yrs <- ask_num("大聯盟年資 (years)", round(AVG_DEFAULTS$years))
  pos <- trimws(readline("守備位置 (1B/2B/SS/3B/OF/C/DH/unknown) [預設 unknown]: "))
  if (!nzchar(pos)) pos <- "unknown"
  
  mkt <- trimws(readline("市場口徑 (auto/fa/league；海外入札自由球員請填 fa) [預設 auto]: "))
  if (!(mkt %in% c("auto", "fa", "league"))) mkt <- "auto"
  
  if (mode == "1") {
    g   <- ask_num("生涯總出賽 (games)",      round(AVG_DEFAULTS$gamesyr * yrs))
    ab  <- ask_num("生涯總打數 (atbats)",     round(AVG_DEFAULTS$gamesyr * AVG_AB_PER_GAME * yrs))
    h   <- ask_num("生涯總安打 (hits)",       round(AVG_DEFAULTS$gamesyr * AVG_AB_PER_GAME * yrs * AVG_DEFAULTS$bavg))
    d2  <- ask_num("生涯二壘安打 (doubles)",  0)
    d3  <- ask_num("生涯三壘安打 (triples)",  0)
    hr  <- ask_num("生涯全壘打 (hruns)",      0)
    bb  <- ask_num("生涯總保送 (bb)",         round(AVG_DEFAULTS$bbyr * yrs))
    sb  <- ask_num("生涯總盜壘 (sbases)",     round(AVG_DEFAULTS$sbasesyr * yrs))
    als <- ask_num("入選全明星次數 (yrsallst)", 0)
    
    predict_salary_2026(
      name = nm, years = yrs, games = g, atbats = ab, hits = h,
      doubles = d2, triples = d3, hruns = hr, bb = bb, sbases = sb,
      yrsallst = als, pos = pos, market_mode = mkt
    )
  } else {
    g_yr   <- ask_num("年均出賽 (gamesyr)",      AVG_DEFAULTS$gamesyr)
    avg_in <- ask_num("打擊率 (如 0.270 或 270)", AVG_DEFAULTS$bavg)
    slg_in <- ask_num("長打率 (如 0.450 或 45)",  AVG_DEFAULTS$slugavg)
    bb_yr  <- ask_num("年均保送 (bbyr)",          AVG_DEFAULTS$bbyr)
    sb_yr  <- ask_num("年均盜壘 (sbasesyr)",      AVG_DEFAULTS$sbasesyr)
    as_in  <- ask_num("全明星入選率% (如 0 或 25)", 0)
    
    predict_salary_2026(
      name = nm, years = yrs, gamesyr = g_yr, bavg = avg_in,
      slugavg = slg_in, bbyr = bb_yr, sbasesyr = sb_yr,
      allstar = as_in, pos = pos, market_mode = mkt
    )
  }
}

# ==============================================================================
# 8. 實際示範：用你提供的兩筆 2026 真實累計數據直接測試
# ==============================================================================
# 鈴木誠也（年資雖 5 年，但屬海外入札簽約，故示範 market_mode = "fa"）
predict_salary_2026(
  name = "Seiya Suzuki", years = 5, games = 675, atbats = 2540,
  hits = 683, doubles = 142, triples = 18, hruns = 113,
  bb = 316, sbases = 39, yrsallst = 0, pos = "OF", market_mode = "fa"
)

# Jake Bauers（年資 7 年，auto 會自動套用 FA 市場校準）
predict_salary_2026(
  name = "Jake Bauers", years = 7, games = 757, atbats = 2181,
  hits = 487, doubles = 100, triples = 7, hruns = 84,
  bb = 321, sbases = 50, yrsallst = 0, pos = "1B", market_mode = "auto"
)

# 取消下面註解即可啟動終端機互動輸入模式：
# interactive_predict()