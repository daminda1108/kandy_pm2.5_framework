# Kaggle (R, CPU): the engine step of the synthetic gate for one quarter of the jobs. Made-up data only.
# Uses p1v2_meta.R and p1v2_cwb.R unchanged: every line of p1v2_meta.R up to and including run_job is evaluated, then the jobs
# run in 4 processes. Each job sets its own bootstrap seed, so the split cannot change a result. Stops if a package version
# differs from the author's machine or if a reference job gives another answer. Built and collected by p1v2_gate_kaggle.py.
SHARD <- 0
t0 <- Sys.time()
root <- list.files("/kaggle/input", pattern = "^p1v2_meta\\.R$", recursive = TRUE, full.names = TRUE)[1]
stopifnot(!is.na(root)); D <- dirname(root)
lib <- "/kaggle/working/lib"; dir.create(lib, showWarnings = FALSE); .libPaths(c(lib, .libPaths()))
want <- c(numDeriv = "2016.8-1.1", metadat = "1.6-0", metafor = "5.2-1", sandwich = "3.1-3",
          clubSandwich = "0.7.1")
for (p in names(want)) {
  have <- tryCatch(as.character(packageVersion(p)), error = function(e) "none")
  if (have != as.character(package_version(want[[p]]))) {
    f <- sprintf("%s_%s.tar.gz", p, want[[p]])
    for (u in c(sprintf("https://cloud.r-project.org/src/contrib/%s", f),
                sprintf("https://cloud.r-project.org/src/contrib/Archive/%s/%s", p, f))) {
      ok <- tryCatch(download.file(u, f, quiet = TRUE) == 0, error = function(e) FALSE, warning = function(w) FALSE)
      if (ok) break
    }
    if (!ok) stop("no source for ", f)
    install.packages(f, lib = lib, repos = NULL, type = "source"); unlink(f)
  }
  if (as.character(packageVersion(p)) != as.character(package_version(want[[p]]))) stop("wrong version of ", p)
}
worker <- '
a <- commandArgs(TRUE); D <- a[1]; shard <- a[2]; .libPaths(c(a[3], .libPaths())); t0 <- Sys.time()
library(parallel)
ex <- parse(file.path(D, "p1v2_meta.R"), keep.source = FALSE)
last <- which(vapply(ex, function(e) is.call(e) && identical(e[[1]], as.name("<-")) && identical(e[[2]], as.name("run_job")), logical(1)))
stopifnot(length(last) == 1)
engine <- function(csv) {                                 # the script, reading csv, up to run_job
  g <- globalenv()
  g$commandArgs <- function(trailingOnly = FALSE) if (trailingOnly) c(csv, "") else c(paste0("--file=", file.path(D, "p1v2_meta.R")), csv, "")
  for (e in ex[seq_len(last)]) eval(e, g)
  split(g$inp, g$inp$job)
}
ref <- read.csv(file.path(D, "canary_plain.csv")); J <- engine(file.path(D, "canary_plain_in.csv"))
got <- do.call(rbind, lapply(J, run_job)); ref <- ref[match(got$job, ref$job), ]
v <- c("est", "se_reml", "df_reml", "p_reml", "se_cr2", "df_cr2", "p_cr2", "p")
gap <- max(abs(as.matrix(got[v]) - as.matrix(ref[v])), na.rm = TRUE)
cat("reference jobs:", nrow(got), "largest difference", format(gap), "\n")
stopifnot(nrow(got) == 14, identical(is.na(got$p), is.na(ref$p)), gap < 1e-4)
J <- engine(list.files(D, pattern = paste0("^in", shard, "[.]csv"), full.names = TRUE)[1])     # Kaggle unpacks the .gz
J <- J[order(vapply(J, function(d) length(unique(d$network)), 1))]                # the slow small panels first
dir.create("res")
left <- function() 11.3 * 3600 - as.numeric(difftime(Sys.time(), t0, units = "secs"))
cat(length(J), "jobs\n")
invisible(mclapply(seq_along(J), function(i) { if (left() > 0) {
  t <- proc.time()[[3]]; r <- run_job(J[[i]]); r$seconds <- proc.time()[[3]] - t; saveRDS(r, sprintf("res/%05d.rds", i)) }; NULL },
  mc.cores = 4, mc.preschedule = FALSE))
f <- list.files("res", full.names = TRUE); res <- do.call(rbind, lapply(f, readRDS))
for (p in c("metafor", "clubSandwich")) res[[p]] <- as.character(packageVersion(p))
res$R <- as.character(getRversion())
con <- gzfile(paste0("engine_", shard, ".csv.gz"), "w"); write.csv(res, con, row.names = FALSE); close(con)
unlink("res", recursive = TRUE)
cat("done", nrow(res), "of", length(J), "; bootstraps", sum(res$cwb == "yes"), "; errors", sum(res$err != ""), "; min",
    round(as.numeric(difftime(Sys.time(), t0, units = "mins"))), "\n")
if (nrow(res) != length(J)) quit(status = 3)
'
writeLines(worker, "worker.R")
Sys.setenv(OMP_NUM_THREADS = "1", OPENBLAS_NUM_THREADS = "1", MKL_NUM_THREADS = "1")
st <- system2("Rscript", c("worker.R", D, SHARD, lib))
unlink(lib, recursive = TRUE)
cat("exit", st, "\n"); if (st != 0) stop("worker failed")
