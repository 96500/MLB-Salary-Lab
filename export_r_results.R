# ============================================================
# 匯出 R 的結果，給 cross_check.py（Python）比對
# 使用方式：和 1001.R、salary_4models.R、mlb1.new.xlsx、players_2026.csv
#           放在同一個資料夾，在 RStudio 把工作目錄設到該資料夾後執行
# 輸出：r_reference.csv（R 的各項結果）、cv_folds_1993.csv（10-fold 分組）
# 註：兩支 R 程式都在暫存資料夾執行，不會覆蓋網站上的圖
# ============================================================
here <- getwd()
tmp  <- file.path(tempdir(), "cross_check"); dir.create(file.path(tmp, "data"), recursive = TRUE)
file.copy(c("1001.R", "salary_4models.R", "players_2026.csv"), tmp)
file.copy("mlb1.new.xlsx", file.path(tmp, "data"))
setwd(tmp)
m1 <- new.env(); source("salary_4models.R", local = m1, encoding = "UTF-8")
m2 <- new.env(); source("1001.R",           local = m2, encoding = "UTF-8")
setwd(here)

out <- list()
add <- function(section, item, metric, value)
  out[[length(out) + 1]] <<- data.frame(section, item, metric, value = unname(value))
add_err <- function(section, item, actual, pred) {
  add(section, item, "RMSE(log)", sqrt(mean((log(pred) - log(actual))^2)))
  add(section, item, "MAE",       mean(abs(pred - actual)) / 1e4)
  add(section, item, "MdAE",      median(abs(pred - actual)) / 1e4)
}

# ---- 方法一：14 位球員 LOOCV ----
nm1 <- c(Null = "常數模型", OLS = "簡單迴歸", Lasso = "Lasso", KNN = "KNN")
for (m in names(nm1)) add_err("方法一 LOOCV", nm1[m], m1$dat$salary, exp(m1$cv_pred[, m]))
for (v in names(coef(m1$ols))) add("方法一 係數", v, "係數", coef(m1$ols)[v])

# ---- 方法二：1993 年 ----
d <- m2$df_train
add("方法二 資料", "1993 年樣本數", "筆數", nrow(d))
ct <- summary(m2$model_ols_v2)$coefficients
for (v in rownames(ct)) {
  add("方法二 優化 OLS", v, "係數", ct[v, "Estimate"])
  add("方法二 優化 OLS", v, "t 值", ct[v, "t value"])
}
for (v in rownames(ct)) add("方法二 優化 Gamma", v, "係數", coef(m2$model_gamma_v2)[v])
add("方法二 優化 OLS", "整體模型", "R²",       summary(m2$model_ols_v2)$r.squared)
add("方法二 簡單迴歸", "整體模型", "R²",       summary(m2$model_base)$r.squared)
add("方法二 優化 OLS", "整體模型", "Smearing", m2$smear_ols_v2)
add("方法二 簡單迴歸", "整體模型", "Smearing", m2$smear_base)

cv_const <- sapply(seq_len(nrow(d)), function(i) exp(mean(d$lsalary[m2$folds != m2$folds[i]])))
s <- "方法二 1993 十折"
add_err(s, "常數模型",       d$salary, cv_const)
add_err(s, "簡單迴歸",       d$salary, m2$cv_base)
add_err(s, "優化 OLS",       d$salary, m2$cv_ols)
add_err(s, "優化 Gamma 迴歸", d$salary, m2$cv_gam)
add_err(s, "集成模型",       d$salary, m2$cv_ens)

# ---- 方法二：2026 年 13 位球員 ----
p <- m2$players_2026; a <- p$actual; s <- "方法二 2026 跨期"
add_err(s, "常數模型", a, sapply(seq_along(a), function(i) exp(mean(log(a[-i])))))
add_err(s, "簡單迴歸",       a, p$pred_base_smear)
add_err(s, "優化 OLS",       a, p$pred_ols_v2)
add_err(s, "優化 Gamma 迴歸", a, p$pred_gamma_v2)
add_err(s, "集成模型",       a, p$pred_ens_raw)
add_err(s, "集成模型＋自由球員校準", a, p$pred_ens_fa_loocv)

ref <- do.call(rbind, out)
ref$value <- sprintf("%.12g", ref$value)
write.csv(ref, "r_reference.csv", row.names = FALSE, fileEncoding = "UTF-8")
write.csv(data.frame(row = seq_len(nrow(d)), fold = m2$folds), "cv_folds_1993.csv", row.names = FALSE)
cat("\n已匯出", nrow(ref), "項 R 結果\n")
