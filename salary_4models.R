# ============================================================
# 2026 球員薪資預測：四模型比較
#   1. 簡單回歸（OLS，基準）
#   2. Lasso（glmnet）
#   3. 穩健回歸（MM 估計，robustbase::lmrob）
#   4. KNN 回歸（可比較球員法）
# 資料：players_2026.csv（14 位球員，只用 2026 年資料）
# 評估：留一交叉驗證（LOOCV）；Lasso 的 lambda 與 KNN 的 k
#       都在每一折的訓練資料內部再用 LOOCV 挑選（巢狀 CV），避免偷看答案
# 需要套件：install.packages(c("glmnet", "robustbase", "ggplot2", "ggrepel", "patchwork"))
# ============================================================

library(glmnet)
library(robustbase)
set.seed(2026)

# ---- 0. 讀資料與衍生變數 ----
dat <- read.csv("players_2026.csv", stringsAsFactors = FALSE)
dat <- within(dat, {
  lsalary      <- log(salary)
  lteamsal     <- log(teamsal)
  gamesyr      <- games / years
  atbatsyr     <- atbats / years
  runsyr       <- runs / years
  hrunsyr      <- hruns / years
  rbisyr       <- rbis / years
  sbyr         <- sb / years
  bbyr         <- bb / years
  soyr         <- so / years
  allstar_rate <- allstar / years
  slugavg      <- (hits + doubles + 2 * triples + 3 * hruns) / atbats
})
n <- nrow(dat)

# 簡單回歸與穩健回歸用同一組變數（經典 MLB 薪資模型）
f_lin <- lsalary ~ years + gamesyr + bavg + hrunsyr + rbisyr

# Lasso：所有候選變數都放進去，讓模型自己挑
x_lasso <- c("years", "gamesyr", "atbatsyr", "runsyr", "hrunsyr", "rbisyr",
             "sbyr", "bbyr", "soyr", "bavg", "slugavg", "fldperc",
             "allstar_rate", "lteamsal", "frstbase", "scndbase", "shrtstop",
             "thrdbase", "outfield", "catcher", "hispan", "black")

# KNN：用來衡量「球員像不像」的變數（不宜太多，否則距離失真）
x_knn <- c("years", "bavg", "slugavg", "hrunsyr", "rbisyr", "sbyr")

# ---- 1. 各模型的「訓練 + 預測」函數 ----
fit_ols <- function(tr, te) predict(lm(f_lin, data = tr), newdata = te)

fit_robust <- function(tr, te) {
  m <- tryCatch(lmrob(f_lin, data = tr, setting = "KS2014"),
                error = function(e) MASS::rlm(f_lin, data = tr, maxit = 100))
  predict(m, newdata = te)
}

fit_lasso <- function(tr, te, s = "lambda.1se") {
  X  <- as.matrix(tr[, x_lasso]); y <- tr$lsalary
  cv <- cv.glmnet(X, y, alpha = 1, nfolds = nrow(tr), grouped = FALSE)
  as.numeric(predict(cv, newx = as.matrix(te[, x_lasso, drop = FALSE]), s = s))
}

# KNN：先用訓練資料的平均與標準差標準化，再取最近 k 人的 log 薪資平均
knn_pred <- function(tr, te, k) {
  mu <- colMeans(tr[, x_knn]); sdv <- apply(tr[, x_knn], 2, sd)
  A  <- scale(tr[, x_knn], mu, sdv)
  B  <- scale(te[, x_knn, drop = FALSE], mu, sdv)
  apply(B, 1, function(b) {
    d <- sqrt(colSums((t(A) - b)^2))
    mean(tr$lsalary[order(d)[1:k]])
  })
}
choose_k <- function(tr, ks = 1:6) {     # 在訓練資料內用 LOOCV 挑 k
  err <- sapply(ks, function(k) {
    p <- sapply(seq_len(nrow(tr)), function(i) knn_pred(tr[-i, ], tr[i, ], k))
    mean((tr$lsalary - p)^2)
  })
  ks[which.min(err)]
}
fit_knn <- function(tr, te) knn_pred(tr, te, choose_k(tr))

# ---- 2. 外層 LOOCV ----
models <- list(OLS = fit_ols, Lasso = fit_lasso, Robust = fit_robust, KNN = fit_knn)
cv_pred <- sapply(models, function(fun) {
  sapply(seq_len(n), function(i) fun(dat[-i, ], dat[i, , drop = FALSE]))
})
cv_pred <- cbind(Null = sapply(seq_len(n), function(i) mean(dat$lsalary[-i])),
                 cv_pred)       # 常數模型（全部猜平均）當最低標準

score <- t(apply(cv_pred, 2, function(p) c(
  RMSE_log       = sqrt(mean((dat$lsalary - p)^2)),
  MAE_萬美元     = mean(abs(dat$salary - exp(p))) / 1e4,
  中位數誤差_萬  = median(abs(dat$salary - exp(p))) / 1e4)))
cat("=== LOOCV 模型比較（越小越好；Null = 全部猜平均）===\n")
print(round(score, 3))

# ---- 3. 用全部 14 筆資料配適，看各模型的解讀 ----
cat("\n=== 1. 簡單回歸 OLS ===\n")
ols <- lm(f_lin, data = dat)
print(round(summary(ols)$coefficients, 4))

cat("\n=== 2. Lasso ===\n")
X <- as.matrix(dat[, x_lasso])
cv_las <- cv.glmnet(X, dat$lsalary, alpha = 1, nfolds = n, grouped = FALSE)
for (s in c("lambda.min", "lambda.1se")) {
  b <- coef(cv_las, s = s)
  b <- b[b[, 1] != 0, , drop = FALSE]
  cat(sprintf("\n%s = %.4f，留下的變數：\n", s, cv_las[[s]]))
  print(round(b, 4))
}

cat("\n=== 3. 穩健回歸（MM 估計）===\n")
rob <- tryCatch(lmrob(f_lin, data = dat, setting = "KS2014"),
                error = function(e) MASS::rlm(f_lin, data = dat, maxit = 100))
cat("使用方法：", class(rob)[1], "\n")
print(round(cbind(OLS = coef(ols), Robust = coef(rob)), 4))
w <- if (inherits(rob, "lmrob")) weights(rob, type = "robustness") else rob$w
cat("\n各球員的穩健權重（越接近 0 = 越被視為離群）：\n")
print(data.frame(name = dat$name, weight = round(w, 3))[order(w), ],
      row.names = FALSE)

cat("\n=== 4. KNN 可比較球員 ===\n")
k_best <- choose_k(dat)
cat("LOOCV 選出的 k =", k_best, "\n")
Z <- scale(dat[, x_knn])
D <- as.matrix(dist(Z)); diag(D) <- Inf
comps <- t(apply(D, 1, function(r) dat$name[order(r)[1:k_best]]))
print(data.frame(name = dat$name, 最像的球員 = apply(comps, 1, paste, collapse = "、")),
      row.names = FALSE)

# ---- 4. LOOCV 預測明細 ----
tab <- data.frame(name = dat$name, actual = dat$salary,
                  round(exp(cv_pred[, c("OLS", "Lasso", "Robust", "KNN")])))
cat("\n=== LOOCV 預測薪資（美元；每位球員都是在「沒看過他」的情況下預測）===\n")
print(tab[order(-tab$actual), ], row.names = FALSE)
write.csv(tab, "loocv_predictions_4models.csv", row.names = FALSE)

# ---- 5. 預測新球員（四個模型都用全部資料重新配適）----
new_player <- data.frame(years = 6, games = 800, atbats = 2900, runs = 420,
                         hits = 760, doubles = 150, triples = 10, hruns = 120,
                         rbis = 400, sb = 60, bb = 280, so = 700, allstar = 1,
                         bavg = 760 / 2900, fldperc = 0.985, teamsal = 250e6,
                         frstbase = 0, scndbase = 0, shrtstop = 0, thrdbase = 0,
                         outfield = 1, catcher = 0, hispan = 0, black = 0)
new_player <- within(new_player, {
  lteamsal <- log(teamsal); gamesyr <- games / years; atbatsyr <- atbats / years
  runsyr <- runs / years; hrunsyr <- hruns / years; rbisyr <- rbis / years
  sbyr <- sb / years; bbyr <- bb / years; soyr <- so / years
  allstar_rate <- allstar / years
  slugavg <- (hits + doubles + 2 * triples + 3 * hruns) / atbats
})
cat("\n=== 新球員預測薪資（美元）===\n")
print(round(sapply(models, function(fun) unname(exp(fun(dat, new_player))))))

# ---- 6. 圖 ----
# 圖會同時「顯示在 RStudio 的 Plots 視窗」並「存成 png 到工作目錄」
lim <- range(c(dat$salary, exp(cv_pred))) / 1e6 + c(-1, 1)
n_lab <- 5                          # 每張圖標出誤差最大的幾位球員，可自行調整
library(ggplot2)
library(ggrepel)                    # 自動錯開標籤，避免名字疊在一起
# 圖上各格標題用的中文名稱（左邊是程式內部名稱，右邊是顯示名稱）
model_label <- c(Null = "常數模型", OLS = "簡單回歸", Lasso = "Lasso",
                 Robust = "穩健回歸", KNN = "KNN 回歸")
plot_df <- do.call(rbind, lapply(names(model_label), function(m) {
  err <- abs(dat$lsalary - cv_pred[, m])
  data.frame(model  = sprintf("%s   RMSE(log) = %.3f", model_label[m], score[m, "RMSE_log"]),
             name   = dat$name,
             actual = dat$salary / 1e6,
             pred   = exp(cv_pred[, m]) / 1e6,
             big    = rank(-err) <= n_lab)
}))
plot_df$model <- factor(plot_df$model, levels = unique(plot_df$model))

# 畫一格（或多格）的共用函數；base = TRUE 時用灰色標題，表示「比較基準」
one_panel <- function(d, ncol = 1, base = FALSE) {
  ggplot(d, aes(actual, pred)) +
    geom_abline(slope = 1, intercept = 0, linetype = 2, colour = "grey50") +
    geom_point(aes(colour = big), size = 2.5) +
    geom_text_repel(data = subset(d, big), aes(label = name),
                    size = 3.2, min.segment.length = 0, box.padding = 0.5,
                    max.overlaps = Inf, seed = 2026) +
    scale_colour_manual(values = c(`FALSE` = "#2a6f97", `TRUE` = "#d1495b"),
                        labels = c("Others", paste("Top", n_lab, "errors")),
                        name = NULL) +
    coord_equal(xlim = lim, ylim = lim) +
    facet_wrap(~ model, ncol = ncol) +
    labs(x = "Actual salary (USD million)", y = "LOOCV predicted (USD million)") +
    theme_bw(base_size = 12) +
    theme(legend.position = "bottom",
          strip.background = element_rect(fill = if (base) "grey35" else "grey85"),
          strip.text = element_text(colour = if (base) "white" else "black",
                                    face = if (base) "bold" else "plain"))
}

# 左欄：常數模型（基準），上下留白讓它置中；右邊：四個模型 2 x 2
library(patchwork)
null_lab <- levels(plot_df$model)[1]
p_null <- one_panel(droplevels(subset(plot_df, model == null_lab)), base = TRUE) +
  labs(subtitle = "比較基準：全部猜平均")
p_four <- one_panel(droplevels(subset(plot_df, model != null_lab)), ncol = 2)
p_compare <- (plot_spacer() / p_null / plot_spacer() +
                plot_layout(heights = c(1, 2, 1))) | p_four
p_compare <- p_compare +
  plot_layout(widths = c(1, 2), guides = "collect") +
  plot_annotation(title = "2026 salary: actual vs LOOCV prediction (dashed = perfect)",
                  subtitle = "左：常數模型（基準）；右：四個模型。點越靠近虛線越準，RMSE 越小越好") &
  theme(legend.position = "bottom")
draw_compare <- function() print(p_compare)
draw_lasso <- function() {
  op <- par(mfrow = c(1, 2)); on.exit(par(op))
  plot(cv_las, main = "Lasso: LOOCV error vs log(lambda)\n\n")
  plot(cv_las$glmnet.fit, xvar = "lambda", label = TRUE,
       main = "Lasso coefficient path\n\n")
}

draw_compare()                      # 顯示：常數模型 + 四模型 實際 vs 預測
ggsave("compare_4models.png", p_compare, width = 14, height = 9.5, dpi = 150)

draw_lasso()                        # 顯示：Lasso 路徑（Plots 視窗按左箭頭可看上一張）
png("lasso_path.png", width = 1200, height = 600, res = 120)
draw_lasso(); dev.off()

cat("\n圖檔已存到：", getwd(), "\n")
