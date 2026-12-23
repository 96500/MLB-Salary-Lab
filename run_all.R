# ============================================================
# 一次跑完所有 R 程式，並核對主要數字
# 使用方式：在 RStudio 打開這個檔案，選單 Session > Set Working Directory >
#           To Source File Location，再按右上角的 Source
# 缺少的套件會自動安裝，第一次執行可能要幾分鐘
# ============================================================
if (!file.exists("run_all.R")) stop("工作目錄不對：請先用 Session > Set Working Directory > To Source File Location")

need <- c("glmnet", "robustbase", "ggplot2", "ggrepel", "patchwork", "readxl", "car")
miss <- need[!vapply(need, requireNamespace, logical(1), quietly = TRUE)]
if (length(miss)) install.packages(miss)

run <- function(file) {
  cat("執行", file, "...\n")
  env <- new.env(parent = globalenv())
  invisible(capture.output(source(file, local = env, encoding = "UTF-8")))
  env
}
m1   <- run("salary_4models.R")
run("plot_method2.R")
run("export_r_results.R")
sens <- run("sensitivity_1993.R")$out

ref  <- read.csv("r_reference.csv", fileEncoding = "UTF-8")
pick <- function(sec, it) ref$value[ref$section == sec & ref$item == it & ref$metric == "RMSE(log)"]
check <- data.frame(
  項目 = c("方法一 簡單迴歸", "方法一 穩健迴歸", "方法一 KNN",
           "方法二 1993 集成模型", "方法二 2026 優化 OLS", "方法二 2026 集成模型", "敏感度 修正後優化 OLS"),
  預期 = c(0.486, 0.491, 0.548, 0.667, 0.411, 0.427, 0.657),
  實際 = round(c(m1$score["OLS", "RMSE_log"], m1$score["Robust", "RMSE_log"], m1$score["KNN", "RMSE_log"],
                 pick("方法二 1993 十折", "集成模型"), pick("方法二 2026 跨期", "優化 OLS"),
                 pick("方法二 2026 跨期", "集成模型"), sens$十折_優化OLS[2]), 3))
check$結果 <- ifelse(abs(check$預期 - check$實際) < 0.0015, "一致", "不一致")
print(check, row.names = FALSE)
cat("\n", R.version.string, "，", format(Sys.time(), "%Y-%m-%d %H:%M"), "\n", sep = "")
cat(if (all(check$結果 == "一致")) "全部一致，重跑成功。\n" else "有不一致的項目，請把這個畫面截圖留存。\n")
