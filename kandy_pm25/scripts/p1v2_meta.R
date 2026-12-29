# Paper 1 v2 confirmatory engine (frozen plan §10.1; Amendment 3 F3 pooled V, F9 df record).
#
# Usage:  Rscript p1v2_meta.R <in.csv> <out.csv>
#   in.csv columns: job, yi, vi, network, city, alt ("less" | "greater" | "two.sided" | "fit"), margin
#   "fit" = estimate and variances only (the H3 prediction interval): no p-value, so no bootstrap either.
#   optional: m_<name> moderator columns and `test` (the tested one); without them the mean is tested.
#   Each job is one test: yi - margin is tested against 0. The caller pools V (F3) before writing vi.
#   out.csv: one row per job with the REML-t and CR2 results and p = max(p_reml, p_cr2) (both must reject).
#
# The calls are the plan's, verbatim apart from the one-/two-sided mapping:
#   rma.mv(yi, V, random = ~ 1 | network/city, method = "REML", test = "t", dfs = "contain", sparse = TRUE)
#   robust(fit, cluster = network, clubSandwich = TRUE)                  # CR2 + Satterthwaite
#   wildmeta::Wald_test_cwb(..., auxiliary_dist = "Webb six") when the CR2 df < 4   # cluster wild bootstrap
#     -> run as cwb_wald() from p1v2_cwb.R: wildmeta 0.3.2 cannot impose the null on an intercept-only model (its
#        null model would have no columns); p1v2_cwb.R is the same algorithm with null fitted values 0, checked
#        draw for draw against wildmeta on models with a moderator (p1v2_cwb_check.R).
# Engine constants (R = 4999, seed, df < 4, Webb six weights) match spec engine: (test_p1v2_score.py checks).
# If the bootstrap cannot be computed (every refit fails) the job is marked cwb = "error" and p = NA: the engine
# never substitutes a different test silently.
suppressPackageStartupMessages({ library(metafor); library(clubSandwich) })
has_wm <- requireNamespace("wildmeta", quietly = TRUE)
local({
  f <- sub("^--file=", "", grep("^--file=", commandArgs(trailingOnly = FALSE), value = TRUE))
  source(file.path(dirname(normalizePath(f[1])), "p1v2_cwb.R"))
})

args <- commandArgs(trailingOnly = TRUE)
inp <- read.csv(args[1], stringsAsFactors = FALSE)
inp$network <- as.character(inp$network); inp$city <- as.character(inp$city)

one_p <- function(t, df, alt) {
  if (alt == "fit") return(NA_real_)
  if (alt == "less") return(pt(t, df, lower.tail = TRUE))
  if (alt == "greater") return(pt(t, df, lower.tail = FALSE))
  2 * pt(-abs(t), df)
}

run_job <- function(d) {
  alt <- d$alt[1]
  y <- d$yi - d$margin
  out <- list(job = d$job[1], n_city = nrow(d), n_net = length(unique(d$network)), est = NA, se_reml = NA,
              df_reml = NA, p_reml = NA, se_cr2 = NA, df_cr2 = NA, p_cr2 = NA, cwb = "no", p = NA,
              tau2_net = NA, tau2_city = NA, cwb_failed_refits = NA, err = "")
  mods <- grep("^m_", names(d), value = TRUE)
  mods <- mods[vapply(mods, function(m) !any(is.na(d[[m]])), logical(1))]
  target <- if (length(mods)) d$test[1] else NA
  if (length(mods) && !(target %in% mods)) { out$err <- "tested moderator missing"; return(as.data.frame(out)) }
  fit_on <- function(yy, ctrl, use = mods) {
    if (length(use)) rma.mv(yy, d$vi, mods = reformulate(use), random = ~ 1 | network/city, data = d, method = "REML",
                            test = "t", dfs = "contain", sparse = TRUE, control = ctrl)
    else rma.mv(yy, d$vi, random = ~ 1 | network/city, data = d, method = "REML", test = "t",
                dfs = "contain", sparse = TRUE, control = ctrl)
  }
  second <- list(optimizer = "optim", optmethod = "Nelder-Mead")
  ctrl <- list()
  fit <- tryCatch(fit_on(y, ctrl), error = function(e) e)
  if (inherits(fit, "error")) {
    # nlminb is metafor's default and fails when the between-network variance is 0: the fallback must be another one
    ctrl <- second
    fit <- tryCatch(fit_on(y, ctrl), error = function(e) e)
  }
  if (inherits(fit, "error")) { out$err <- conditionMessage(fit); return(as.data.frame(out)) }
  j <- if (length(mods)) match(target, rownames(fit$beta)) else 1
  if (is.na(j)) { out$err <- "tested moderator dropped from the fit"; return(as.data.frame(out)) }
  out$est <- as.numeric(coef(fit))[j]; out$se_reml <- fit$se[j]; out$df_reml <- rep_len(fit$ddf, length(fit$se))[j]
  out$p_reml <- one_p(fit$zval[j], out$df_reml, alt)
  out$tau2_net <- fit$sigma2[1]; out$tau2_city <- fit$sigma2[2]
  rob <- tryCatch(robust(fit, cluster = d$network, clubSandwich = TRUE), error = function(e) e)
  if (inherits(rob, "error")) { out$err <- paste("robust:", conditionMessage(rob)); return(as.data.frame(out)) }
  rdf <- rep_len(rob$ddf, length(rob$se))[j]
  out$se_cr2 <- rob$se[j]; out$df_cr2 <- rdf
  out$p_cr2 <- one_p(rob$zval[j], rdf, alt)
  if (alt != "fit" && is.finite(rdf) && rdf < 4) {
    # H0: mean of y (= yi - margin) is 0, so the null model is empty: fitted values 0, residuals y. Every refit
    # uses the same arguments as the fit above and, like it, the second optimiser where the first one fails.
    # With moderators the null model is the fit without the tested one.
    pred <- if (length(mods)) as.numeric(fitted(fit_on(y, ctrl, setdiff(mods, target)))) else rep(0, length(y))
    cwb <- tryCatch(cwb_wald(full_fit = fit, y = y, pred = pred,
                             refit = function(yb) tryCatch(fit_on(yb, ctrl), error = function(e) fit_on(yb, second)),
                             cluster = d$network, C_mat = clubSandwich::constrain_zero(j, coefs = coef(fit)),
                             R = 4999, seed = 20261217, auxiliary_dist = "Webb six"),
                    error = function(e) e)
    if (inherits(cwb, "error") || !is.finite(cwb$p_val)) {
      out$cwb <- "error"; out$p <- NA
      out$err <- paste("cwb:", if (inherits(cwb, "error")) conditionMessage(cwb) else "every refit failed")
      return(as.data.frame(out))
    }
    out$cwb_failed_refits <- cwb$n_failed
    # one-sided from the two-sided F (= t^2) p: under H0, y* = w * y with weights symmetric about 0, so -w is as
    # likely as w and the bootstrap t is symmetric; halving by the sign of the estimate is then exact.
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
