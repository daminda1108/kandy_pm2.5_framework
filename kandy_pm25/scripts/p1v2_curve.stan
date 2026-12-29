// Paper 1 v2 curve model (frozen plan 10.2): what the k-th monitor adds, by city within network.
//   theta_c(k) = theta1_c + log[phi_c + (1 - phi_c) g(k)],  g = k^-gamma (form 0) or exp(-gamma (k - 1)) (form 1)
//   theta1_c   = b0 + x'b + u1 + v1;   logit phi_c = a0 + x'a + u2 + v2;   log gamma = g0 + u3     (u: network, v: city)
//   y_c ~ MVN(theta_c, V_c + sig^2 I): V_c is day-to-day noise; sig is what one smooth curve misses at each k (Amendment 10, M7).
//   v1 enters linearly and is integrated out exactly: given v2 it is normal with SD s, so y_c ~ MVN(mu, V_c + sig^2 I + s^2 11').
data {
  int<lower=1> C;                          // cities
  int<lower=1> N;                          // networks
  int<lower=1> K;                          // longest curve
  int<lower=0> P;                          // standardised city covariates
  array[C] int<lower=1, upper=N> net;
  array[C] int<lower=1, upper=K> nk;       // points of city c: the first nk[c] of kval
  vector<lower=1>[K] kval;
  matrix[C, K] y;
  array[C] matrix[K, K] V;                 // V_c in the leading nk[c] block
  matrix[C, P] X;
  int<lower=0, upper=1> form;
}
transformed data {
  vector[K] lk = form == 0 ? log(kval) : kval - 1;
}
parameters {
  real b0;
  real a0;
  real g0;
  vector[P] b;
  vector[P] a;
  vector<lower=0>[3] sn;
  vector<lower=0>[2] sc;
  real<lower=0> sig;
  cholesky_factor_corr[3] Ln;
  cholesky_factor_corr[2] Lc;
  matrix[3, N] zn;
  vector[C] zc;                            // v2 / sc[2]
}
transformed parameters {
  matrix[3, N] u = diag_pre_multiply(sn, Ln) * zn;
}
model {
  real s2 = square(sc[1] * Lc[2, 2]);
  vector[C] t1 = b0 + X * b + u[1, net]' + sc[1] * Lc[2, 1] * zc;
  vector[C] lp = a0 + X * a + u[2, net]' + sc[2] * zc;
  row_vector[N] gam = exp(g0 + u[3]);
  b0 ~ normal(-0.5, 1);
  a0 ~ normal(-1.5, 1.5);
  g0 ~ normal(0, 0.5);
  b ~ normal(0, 0.5);
  a ~ normal(0, 0.5);
  sn ~ std_normal();
  sc ~ std_normal();
  sig ~ normal(0, 0.1);
  Ln ~ lkj_corr_cholesky(2);
  Lc ~ lkj_corr_cholesky(2);
  to_vector(zn) ~ std_normal();
  zc ~ std_normal();
  for (c in 1:C) {
    int m = nk[c];
    real phi = inv_logit(lp[c]);
    vector[m] mu = t1[c] + log(phi + (1 - phi) * exp(-gam[net[c]] * lk[1:m]));
    y[c, 1:m]' ~ multi_normal_cholesky(mu, cholesky_decompose(add_diag(V[c][1:m, 1:m] + s2, square(sig))));
  }
}
generated quantities {
  real phi = inv_logit(a0);                // the typical city of a typical network
  real theta_inf = b0 + log_inv_logit(a0);
  real gamma = exp(g0);
}
