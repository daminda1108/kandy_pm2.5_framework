# Paper 1 v2: cluster wild bootstrap (CWB) Wald test for the confirmatory engine (p1v2_meta.R), 2026-12-21.
#
# Why this file exists: plan §10.1 calls wildmeta::Wald_test_cwb when the CR2 df < 4. wildmeta 0.3.2 imposes the
# null by refitting the model without the constrained columns, so for an intercept-only model (every p1v2 job:
# y - margin against 0) the null model has no columns and wildmeta stops ("Xmat %*% Cnull_reduced"). This is the same
# algorithm written so that an empty null model is allowed (null fitted values = 0, null residuals = y).
#
# Algorithm (wildmeta 0.3.2 defaults, Joshi, Pustejovsky & Beretvas 2022, Res. Synth. Methods 13:457-477):
#   1. null fitted values pred and residuals res = y - pred (pred = 0 when the null model has no columns);
#   2. adjust = "CR0": residuals are not rescaled;
#   3. set.seed(seed); R times: one weight per cluster (factor-level order), y* = pred + res * w[cluster];
#      all R draws are generated before any refit, as wildmeta does without future.apply;
#   4. refit the full model on y*, F* = clubSandwich::Wald_test(fit*, C, vcov = vcovCR(fit*, CR0), "Naive-F")$Fstat;
#      a refit that fails gives NA;
#   5. p = mean(F* > F_obs, na.rm = TRUE), F_obs from the full model with the same vcov type and test.
# With the same seed, weights and model this reproduces wildmeta draw for draw wherever wildmeta runs
# (scripts/tests/test_p1v2_score.py::test_cwb_matches_wildmeta checks it on models with a moderator).

cwb_wild_wts <- function(auxiliary_dist, n_clusters) {
  # verbatim from wildmeta 0.3.2 wild_wts(), so that seeds give the same draws
  switch(auxiliary_dist,
         "Rademacher" = sample(c(-1, 1), size = n_clusters, replace = TRUE),
         "Mammen" = sample(c(-(sqrt(5) - 1) / 2, (sqrt(5) + 1) / 2), size = n_clusters, replace = TRUE,
                           prob = c((sqrt(5) + 1) / (2 * sqrt(5)), (sqrt(5) - 1) / (2 * sqrt(5)))),
         "Webb six" = sample(c(-sqrt(3:1), sqrt(1:3)) / sqrt(2), size = n_clusters, replace = TRUE),
         "uniform" = stats::runif(n = n_clusters, min = -sqrt(3), max = sqrt(3)),
         "standard normal" = stats::rnorm(n = n_clusters),
         stop("unknown auxiliary_dist: ", auxiliary_dist))
}

# full_fit: the fitted full model (class rma). refit: function(y_new) -> rma, the full model refitted on y_new with
# every other argument unchanged. y: the outcome the full model was fitted on. pred: null-model fitted values (0 for
# an empty null model). C_mat: constraint matrix (clubSandwich::constrain_zero(...) applied to coef(full_fit)).
cwb_wald <- function(full_fit, refit, y, pred, cluster, C_mat, R, seed, auxiliary_dist = "Webb six",
                     type = "CR0", test = "Naive-F") {
  cluster <- as.factor(cluster)
  res <- y - pred
  n_clusters <- nlevels(cluster)
  if (!is.null(seed)) set.seed(seed)
  Y <- replicate(R, {
    w <- cwb_wild_wts(auxiliary_dist, n_clusters)
    pred + res * w[cluster]
  }, simplify = FALSE)
  boots <- vapply(Y, function(yb) {
    m <- tryCatch(refit(yb), error = function(e) NA)
    if (!inherits(m, "rma")) return(NA_real_)
    v <- clubSandwich::vcovCR(m, cluster = cluster, type = type)
    as.numeric(clubSandwich::Wald_test(m, constraints = C_mat, vcov = v, test = test)$Fstat)
  }, numeric(1))
  v0 <- clubSandwich::vcovCR(full_fit, cluster = cluster, type = type)
  org <- as.numeric(clubSandwich::Wald_test(full_fit, constraints = C_mat, vcov = v0, test = test)$Fstat)
  list(p_val = mean(boots > org, na.rm = TRUE), F_obs = org, n_failed = sum(is.na(boots)), boots = boots)
}
