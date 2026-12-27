// Paper 1 v2 curve model (frozen plan 10.2): what the k-th monitor adds, by city within network.
//   theta_c(k) = theta1_c + log[phi_c + (1 - phi_c) g(k)],  g = k^-gamma (form 0) or exp(-gamma (k - 1)) (form 1)
//   theta1_c   = b0 + x'b + u1 + v1;   logit phi_c = a0 + x'a + u2 + v2;   log gamma = g0 + u3     (u: network, v: city)
//   y_c ~ MVN(theta_c, V_c). v1 enters linearly and is integrated out exactly: given v2 it is normal with SD s, so
//   y_c ~ MVN(mu, V_c + s^2 11'), evaluated through the inverse Cholesky factor of V_c.
data {
  int<lower=1> C;                          // cities
  int<lower=1> N;                          // networks
  int<lower=1> K;                          // longest curve
  int<lower=0> P;                          // standardised city covariates
  array[C] int<lower=1, upper=N> net;
  array[C] int<lower=1, upper=K> nk;       // points of city c: the first nk[c] of kval
  vector<lower=1>[K] kval;
  matrix[C, K] y;
  array[C] matrix[K, K] L;                 // Cholesky factor of V_c in the leading nk[c] block
  matrix[C, P] X;
  int<lower=0, upper=1> form;
}
transformed data {
  vector[K] lk = form == 0 ? log(kval) : kval - 1;
  array[C] matrix[K, K] W;                 // L_c^-1 in the leading block, 0 elsewhere
  matrix[K, C] w1;                         // L_c^-1 1
  vector[C] ww;
  matrix[K, C] wy;
  for (c in 1:C) {
    int m = nk[c];
    W[c] = rep_matrix(0, K, K);
    W[c][1:m, 1:m] = mdivide_left_tri_low(L[c][1:m, 1:m], identity_matrix(m));
    w1[, c] = W[c] * rep_vector(1, K);
    ww[c] = dot_self(w1[, c]);
    wy[, c] = W[c] * y[c]';
  }
}
parameters {
  real b0;
  real a0;
  real g0;
  vector[P] b;
  vector[P] a;
  vector<lower=0>[3] sn;
  vector<lower=0>[2] sc;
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
  Ln ~ lkj_corr_cholesky(2);
  Lc ~ lkj_corr_cholesky(2);
  to_vector(zn) ~ std_normal();
  zc ~ std_normal();
  for (c in 1:C) {
    real phi = inv_logit(lp[c]);
    vector[K] e = wy[, c] - w1[, c] * t1[c] - W[c] * log(phi + (1 - phi) * exp(-gam[net[c]] * lk));
    real h = 1 + s2 * ww[c];
    target += -0.5 * (dot_self(e) - s2 * square(dot_product(w1[, c], e)) / h + log(h));
  }
}
generated quantities {
  real phi = inv_logit(a0);                // the typical city of a typical network
  real theta_inf = b0 + log_inv_logit(a0);
  real gamma = exp(g0);
}
