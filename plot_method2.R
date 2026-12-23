# ============================================================
# 方法二比較圖：1993 大樣本 10-Fold CV（上）與 2026 跨期樣本外預測（下）
#   左欄：簡單迴歸（OLS）　右欄：集成模型（優化 OLS + 優化 Gamma 迴歸）
# 使用方式：把本檔、1001.R、mlb1.new.xlsx 放在同一個資料夾，
#           在 RStudio 把工作目錄設到該資料夾後執行 source("plot_method2.R")
# 輸出：compare_method2.png（同時顯示在 Plots 視窗）
# 需要套件：install.packages(c("readxl", "car", "ggplot2", "ggrepel", "patchwork"))
# ============================================================

library(ggplot2)
library(ggrepel)
library(patchwork)

# ---- 0. 先執行 1001.R 取得模型與預測值 ----
# 1001.R 讀的是 data/mlb1.new.xlsx；若資料放在同一層，先自動複製一份到 data/
if (!file.exists("data/mlb1.new.xlsx") && file.exists("mlb1.new.xlsx")) {
  dir.create("data", showWarnings = FALSE)
  file.copy("mlb1.new.xlsx", "data/mlb1.new.xlsx")
}
source("1001.R", encoding = "UTF-8")

# ---- 1. 共用計算 ----
rmse_log <- function(actual, pred) sqrt(mean((log(pred) - log(actual))^2))

# 常數模型（每一折都猜訓練資料 log 薪資的平均，和方法一相同）：用來算「較常數模型降誤 %」
cv_const <- numeric(nrow(df_train))
for (f in seq_len(k)) {
  cv_const[folds == f] <- exp(mean(df_train$lsalary[folds != f]))
}

r_93 <- c(const = rmse_log(df_train$salary, cv_const),
          base  = rmse_log(df_train$salary, cv_base),
          ens   = rmse_log(df_train$salary, cv_ens))
mae_93 <- c(base = mean(abs(cv_base - df_train$salary)),
            ens  = mean(abs(cv_ens  - df_train$salary))) / 1e4

p26 <- players_2026
r_26 <- c(base = rmse_log(p26$actual, p26$pred_base_smear),
          ols  = rmse_log(p26$actual, p26$pred_ols_v2),
          ens  = rmse_log(p26$actual, p26$pred_ens_raw))
mae_26_base <- mean(abs(p26$pred_base_smear - p26$actual)) / 1e4
med_26_ens  <- median(abs(p26$pred_ens_raw - p26$actual)) / 1e4

# ---- 2. 畫圖用的共用設定 ----
col_base <- "#7a8699"; col_ens <- "#2a6f97"; col_red <- "#d1495b"
n_lab <- 4      # 下排標出誤差最大的幾位球員

note_box <- function(x, y, text, colour) {
  annotate("label", x = x, y = y, label = text, hjust = 0, vjust = 1,
           size = 3.4, colour = colour, fill = "white",
           label.size = 0.3, label.r = unit(0, "pt"))
}
base_theme <- theme_bw(base_size = 12) +
  theme(plot.title = element_text(size = 13, hjust = 0.5, lineheight = 1.1),
        panel.grid.minor = element_blank(),
        legend.position = "none")

# 上排：1993 10-Fold CV（log 尺度）
panel_93 <- function(pred, colour, title, note) {
  d <- data.frame(actual = df_train$lsalary, pred = log(pred))
  lim <- range(c(d$actual, d$pred))
  ggplot(d, aes(actual, pred)) +
    geom_abline(slope = 1, intercept = 0, linetype = 2, colour = "grey40") +
    geom_point(colour = colour, alpha = 0.65, size = 1.6) +
    note_box(lim[1], lim[2], note, "grey25") +
    coord_cartesian(xlim = lim, ylim = lim) +
    labs(title = title, x = "1993 實際 log(薪資)", y = "10-Fold CV 預測 log(薪資)") +
    base_theme
}

# 下排：2026 跨期預測（百萬美元）
panel_26 <- function(pred, title, note, title_colour = "black") {
  d <- data.frame(name = p26$name, actual = p26$actual / 1e6, pred = pred / 1e6)
  err <- abs(log(d$pred) - log(d$actual))
  d$big <- rank(-err) <= n_lab
  lim <- c(0, max(c(d$actual, d$pred)) * 1.08)
  ggplot(d, aes(actual, pred)) +
    geom_abline(slope = 1, intercept = 0, linetype = 2, colour = "grey40") +
    geom_point(aes(colour = big), size = 2.6) +
    geom_text_repel(data = subset(d, big), aes(label = name), colour = col_red,
                    size = 3.4, min.segment.length = 0, box.padding = 0.6,
                    max.overlaps = Inf, seed = 2026) +
    scale_colour_manual(values = c(`FALSE` = col_ens, `TRUE` = col_red)) +
    note_box(lim[1] + 0.5, lim[2], note, "grey25") +
    coord_cartesian(xlim = lim, ylim = lim) +
    labs(title = title, x = "2026 實際薪資（百萬美元）", y = "跨期預測薪資（百萬美元）") +
    base_theme +
    theme(plot.title = element_text(colour = title_colour))
}

# ---- 3. 四張圖 ----
p1 <- panel_93(cv_base, col_base,
  sprintf("1993 大樣本 10-Fold CV（N = %d）\n簡單迴歸　RMSE(log) = %.3f", nrow(df_train), r_93["base"]),
  sprintf("R² = %.3f（1993 全樣本）\nMAE = %.1f 萬美元", summary(model_base)$r.squared, mae_93["base"]))

p2 <- panel_93(cv_ens, col_ens,
  sprintf("1993 大樣本 10-Fold CV（N = %d）\n集成模型　RMSE(log) = %.3f", nrow(df_train), r_93["ens"]),
  sprintf("優化 OLS R² = %.3f（較常數模型降誤 %.0f%%）\nMAE = %.1f 萬美元（較簡單迴歸 %+.1f%%）",
          summary(model_ols_v2)$r.squared, (1 - r_93["ens"] / r_93["const"]) * 100,
          mae_93["ens"], (mae_93["ens"] / mae_93["base"] - 1) * 100))

p3 <- panel_26(p26$pred_base_smear,
  sprintf("2026 跨期樣本外驗證（N = %d）\n簡單迴歸　RMSE(log) = %.3f", nrow(p26), r_26["base"]),
  sprintf("MAE = %.1f 萬美元", mae_26_base))

p4 <- panel_26(p26$pred_ens_raw,
  sprintf("2026 跨期樣本外驗證（N = %d）\n集成模型　RMSE(log) = %.3f", nrow(p26), r_26["ens"]),
  sprintf("優化 OLS RMSE(log) = %.3f｜集成模型 = %.3f\n集成模型 中位數誤差 = %.1f 萬美元",
          r_26["ols"], r_26["ens"], med_26_ens),
  title_colour = "#b0283a")

p_method2 <- (p1 | p2) / (p3 | p4) +
  plot_annotation(
    title = "方法二模型驗證：1993 大樣本 10-Fold CV（上）與 2026 跨期樣本外預測（下）",
    subtitle = sprintf("虛線代表完美預測；紅點為 2026 誤差最大的 %d 位球員", n_lab),
    theme = theme(plot.title = element_text(size = 16, face = "bold", hjust = 0.5),
                  plot.subtitle = element_text(size = 12, colour = "grey35", hjust = 0.5)))

print(p_method2)
ggsave("compare_method2.png", p_method2, width = 14, height = 9.5, dpi = 150)
cat("\n圖檔已存到：", file.path(getwd(), "compare_method2.png"), "\n")
