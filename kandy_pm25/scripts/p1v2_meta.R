# Paper 1 v2 confirmatory engine (frozen plan §10.1; Amendment 3 F3 pooled V, F9 df record).
#
# Usage:  Rscript p1v2_meta.R <in.csv> <out.csv>
#   in.csv columns: job, yi, vi, network, city, alt ("less" | "greater" | "two.sided"), margin
#   Each job is one test: yi - margin is tested against 0. The caller pools V (F3) before writing vi.
#   out.csv: one row per job with the REML-t and CR2 results and p = max(p_reml, p_cr2) (both must reject).
#
# The calls are the plan's, verbatim apart from the one-/two-sided mapping:
#   rma.mv(yi, V, random = ~ 1 | network/city, method = "REML", test = "t", dfs = "contain", sparse = TRUE)
#   robust(fit, cluster = network, clubSandwich = TRUE)                  # CR2 + Satterthwaite
#   wildmeta::Wald_test_cwb(..., auxiliary_dist = "Webb six") when the CR2 df < 4   # cluster wild bootstrap
# Engine constants (R = 4999, seed, df < 4, Webb six weights) match spec engine: (test_p1v2_score.py checks).
# If the CR2 df < 4 and wildmeta is not installed the job is marked cwb = "unavailable" and p = NA; if wildmeta
# stops on the job (as 0.3.2 does on every intercept-only model) it is marked cwb = "error" and p = NA: the engine
# never substitutes a different test silently.
suppressPackageStartupMessages({ library(metafor); library(clubSandwich) })
has_wm <- requireNamespace("wildmeta", quietly = TRUE)

args <- commandArgs(trailingOnly = TRUE)
inp <- read.csv(args[1], stringsAsFactors = FALSE)
inp$network <- as.character(inp$network); inp$city <- as.character(inp$city)

one_p <- function(t, df, alt) {
  if (alt == "less") return(pt(t, df, lower.tail = TRUE))
  if (alt == "greater") return(pt(t, df, lower.tail = FALSE))
  2 * pt(-abs(t), df)
}

run_job <- function(d) {
  alt <- d$alt[1]
  y <- d$yi - d$margin
  out <- list(job = d$job[1], n_city = nrow(d), n_net = length(unique(d$network)), est = NA, se_reml = NA,
              df_reml = NA, p_reml = NA, se_cr2 = NA, df_cr2 = NA, p_cr2 = NA, cwb = "no", p = NA,
              tau2_net = NA, tau2_city = NA, err = "")
  fit <- tryCatch(rma.mv(y, d$vi, random = ~ 1 | network/city, data = d, method = "REML", test = "t",
                         dfs = "contain", sparse = TRUE),
                  error = function(e) e)
  if (inherits(fit, "error")) {
    fit <- tryCatch(rma.mv(y, d$vi, random = ~ 1 | network/city, data = d, method = "REML", test = "t",
                           dfs = "contain", sparse = TRUE, control = list(optimizer = "nlminb")),
                    error = function(e) e)
  }
  if (inherits(fit, "error")) { out$err <- conditionMessage(fit); return(as.data.frame(out)) }
  out$est <- as.numeric(coef(fit)); out$se_reml <- fit$se; out$df_reml <- fit$ddf
  out$p_reml <- one_p(fit$zval, fit$ddf, alt)
  out$tau2_net <- fit$sigma2[1]; out$tau2_city <- fit$sigma2[2]
  rob <- tryCatch(robust(fit, cluster = d$network, clubSandwich = TRUE), error = function(e) e)
  if (inherits(rob, "error")) { out$err <- paste("robust:", conditionMessage(rob)); return(as.data.frame(out)) }
  out$se_cr2 <- rob$se; out$df_cr2 <- rob$ddf
  out$p_cr2 <- one_p(rob$zval, rob$ddf, alt)
  if (is.finite(rob$ddf) && rob$ddf < 4) {
    if (!has_wm) {
      out$cwb <- "unavailable"; out$p <- NA
      return(as.data.frame(out))
    }
    cwb <- tryCatch(wildmeta::Wald_test_cwb(full_model = fit, constraints = clubSandwich::constrain_zero(1),
                                            R = 4999, seed = 20261217, auxiliary_dist = "Webb six"),
                    error = function(e) e)
    if (inherits(cwb, "error")) {
      # wildmeta 0.3.2 builds its null model by dropping the constrained columns, so an intercept-only model (every
      # job here) leaves no columns and it stops ("Xmat %*% Cnull_reduced"). Mark the job, no substitute test.
      out$cwb <- "error"; out$p <- NA; out$err <- paste("cwb:", conditionMessage(cwb))
      return(as.data.frame(out))
    }
    pc <- cwb$p_val
    out$p_cr2 <- if (alt == "two.sided") pc else if ((alt == "less") == (out$est < 0)) pc / 2 else 1 - pc / 2
    out$cwb <- "yes"
  }
  out$p <- max(out$p_reml, out$p_cr2)
  as.data.frame(out)
}

res <- do.call(rbind, lapply(split(inp, inp$job), run_job))
res$metafor <- as.character(packageVersion("metafor"))
res$clubSandwich <- as.character(packageVersion("clubSandwich"))
res$wildmeta <- if (has_wm) as.character(packageVersion("wildmeta")) else "not installed"
res$cwb_weights <- "Webb six"
write.csv(res, args[2], row.names = FALSE)
