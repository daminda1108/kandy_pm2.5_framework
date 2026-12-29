# Paper 1 v2 multivariate model on P3 (frozen plan 10.1): theta(1), theta(2), theta(3) together, networks as clusters.
# Usage: Rscript p1v2_meta_mv.R <in.csv> <out.csv>
#   in.csv: city, network, k, yi, v1, v2, v3 (row of the city's covariance block); three rows per city, k = 1, 2, 3
#   random = ~ k | network with struct "UN"; "CS" if UN does not converge. Each k also gets a city effect.
suppressPackageStartupMessages({ library(metafor); library(clubSandwich) })
a <- commandArgs(trailingOnly = TRUE)
d <- read.csv(a[1], stringsAsFactors = FALSE)
d <- d[order(d$network, d$city, d$k), ]
stopifnot(all(table(d$city) == 3))
V <- bldiag(lapply(split(d, factor(d$city, unique(d$city))), function(x) as.matrix(x[, c("v1", "v2", "v3")])))
d$kf <- factor(d$k)
one <- function(s) rma.mv(yi, V, mods = ~ 0 + kf, random = list(~ kf | network, ~ 1 | city), struct = s, data = d,
                          method = "REML", test = "t", dfs = "contain", sparse = TRUE)
s <- "UN"
fit <- tryCatch(one("UN"), error = function(e) NULL)
if (is.null(fit)) { s <- "CS"; fit <- one("CS") }
r <- coef_test(fit, vcov = "CR2", cluster = d$network)
write.csv(data.frame(k = 1:3, est = as.numeric(coef(fit)), se_reml = fit$se, se_cr2 = r$SE, df_cr2 = r$df_Satt,
                     struct = s, networks = length(unique(d$network)), cities = length(unique(d$city))), a[2], row.names = FALSE)
