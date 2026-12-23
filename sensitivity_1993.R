# ============================================================
# 敏感度檢查：1993 年資料有兩筆疑似登錄錯誤，修正或刪除後結論會不會改變？
#   第 140 列：打數 106、安打 313（打擊率 .283 反推打數約 1106）
#   第 230 列：安打 298、二壘安打 398（暫以 39 代入；正確值待查）
# 這兩個數字在 Wooldridge 公開的 mlb1 資料裡就是如此，不是我們抄錯。
# 使用方式：和 1001.R、mlb1.new.xlsx 放在同一個資料夾後執行；不會修改任何資料
# 輸出：sensitivity_1993.csv
# ============================================================
src  <- readLines("1001.R", encoding = "UTF-8", warn = FALSE)
at   <- grep("^num_raw_cols", src)[1] - 1
xlsx <- normalizePath("mlb1.new.xlsx"); here <- getwd()
edits <- c("原始資料"     = "",
           "修正兩筆"     = "df_raw$atbats[140] <- 1106; df_raw$doubles[230] <- 39",
           "刪除兩筆"     = "df_raw <- df_raw[-c(140, 230), ]")
rmse <- function(a, p) sqrt(mean((log(p) - log(a))^2))

run <- function(name) {
  dir <- tempfile("sens"); dir.create(file.path(dir, "data"), recursive = TRUE)
  file.copy(xlsx, file.path(dir, "data")); setwd(dir); on.exit(setwd(here))
  writeLines(append(src, edits[[name]], at), "run.R", useBytes = TRUE)
  e <- new.env()
  invisible(capture.output(suppressMessages(source("run.R", local = e, encoding = "UTF-8"))))
  s <- summary(e$model_ols_v2); p <- e$players_2026; y <- e$df_train$salary
  data.frame(資料 = name, 人數 = nrow(e$df_train), 優化OLS_R2 = s$r.squared,
             十折_優化OLS = rmse(y, e$cv_ols), 十折_Gamma = rmse(y, e$cv_gam), 十折_集成 = rmse(y, e$cv_ens),
             跨期_優化OLS = rmse(p$actual, p$pred_ols_v2), 跨期_集成 = rmse(p$actual, p$pred_ens_raw),
             上壘率係數 = coef(s)["obp_approx", 1], 上壘率p = coef(s)["obp_approx", 4],
             長打力係數 = coef(s)["iso", 1], 長打力p = coef(s)["iso", 4])
}
out <- do.call(rbind, lapply(names(edits), run))
out[-(1:2)] <- round(out[-(1:2)], 3)
print(t(out), quote = FALSE)
write.csv(out, "sensitivity_1993.csv", row.names = FALSE, fileEncoding = "UTF-8")
