# Check p1v2_cwb.R against wildmeta 0.3.2 where wildmeta works (models with a moderator), same seed and weights.
# Usage: Rscript p1v2_cwb_check.R <path to p1v2_cwb.R> [R] [n_cases]
# Prints one row per case and exits non-zero if any p differs from wildmeta's.
suppressPackageStartupMessages({ library(metafor); library(clubSandwich); library(wildmeta) })
a <- commandArgs(trailingOnly = TRUE)
source(a[1])
R <- if (length(a) > 1) as.integer(a[2]) else 199
n_cases <- if (length(a) > 2) as.integer(a[3]) else 4

mk <- function(n_net, per, seed, slope) {
  set.seed(seed)
  d <- data.frame(network = as.character(rep(seq_len(n_net), each = per)))
  d$city <- paste0("c", seq_len(nrow(d)))
  d$x <- rnorm(nrow(d))
  u <- rnorm(n_net, 0, 0.3)[as.integer(d$network)]
  d$vi <- runif(nrow(d), 0.01, 0.05)
  d$yi <- -0.2 + slope * d$x + u + rnorm(nrow(d), 0, sqrt(d$vi) + 0.2)
  d
}

rows <- list()
for (case in seq_len(n_cases)) {
  d <- mk(n_net = c(3, 4, 6, 8)[(case - 1) %% 4 + 1], per = 3, seed = 100 + case, slope = c(0, 0.3)[case %% 2 + 1])
  full <- rma.mv(yi ~ x, vi, random = ~ 1 | network/city, data = d, method = "REML", test = "t", sparse = TRUE)
  refit <- function(yb) { d2 <- d; d2$yi <- yb
    rma.mv(yi ~ x, vi, random = ~ 1 | network/city, data = d2, method = "REML", test = "t", sparse = TRUE) }
  for (which in c("slope", "intercept")) {
    if (which == "slope") {
      C <- constrain_zero(2, coefs = coef(full))
      null <- rma.mv(yi ~ 1, vi, random = ~ 1 | network/city, data = d, method = "REML", test = "t", sparse = TRUE)
    } else {
      C <- constrain_zero(1, coefs = coef(full))
      null <- rma.mv(yi ~ x - 1, vi, random = ~ 1 | network/city, data = d, method = "REML", test = "t",
                     sparse = TRUE)
    }
    pred <- as.numeric(fitted(null))
    for (aux in c("Webb six", "Rademacher")) {
      seed <- 20261217 + case
      wm <- suppressWarnings(Wald_test_cwb(full, C, R = R, cluster = d$network, auxiliary_dist = aux, seed = seed))
      me <- suppressWarnings(cwb_wald(full, refit, d$yi, pred, d$network, C, R = R, seed = seed,
                                      auxiliary_dist = aux))
      rows[[length(rows) + 1]] <- data.frame(case = case, n_net = length(unique(d$network)), test = which,
        aux = aux, p_wildmeta = wm$p_val, p_ours = me$p_val, F_obs_wm = attr(wm, "original"), F_obs_ours = me$F_obs,
        max_abs_dF = max(abs(attr(wm, "bootstraps") - me$boots), na.rm = TRUE))
    }
  }
}
out <- do.call(rbind, rows)
print(out, digits = 6, row.names = FALSE)
bad <- out$p_wildmeta != out$p_ours
cat(sprintf("\n%d of %d cases identical p; max |F*_wildmeta - F*_ours| = %.3g\n", sum(!bad), nrow(out),
            max(out$max_abs_dF)))
quit(status = as.integer(any(bad)))
