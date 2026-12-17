"""Branch B: turn the 2027-year (365 scored days) columns of bank_branchB into a stand-alone bank. The oracle of the
2027 year is not stored, so or__q is set to the city's own 2027 estimate: the bank-wide mean of the estimates stands in
for the population mean (unbiased per city to < 0.01 in the in-window banks). Used for POWER only, never for size."""
import pandas as pd
from build_bank import OUT
b = pd.read_parquet(OUT / 'bank_branchB.parquet')
keep = ['net', 'city', 'k_city', 'n_sites', 'pool_min', 'pool_med']
cols = {c[5:]: b[c] for c in b.columns if c.startswith('y27__')}
orc = {'or__' + k: v for k, v in cols.items() if '__' not in k}
d = pd.concat([b[keep], pd.DataFrame(cols), pd.DataFrame(orc)], axis=1)
d.to_parquet(OUT / 'bank_y27.parquet')
print(d.shape, 'median vb th_M_1 2027', d['th_M_1__vb'].median(), 'in-window', b['th_M_1__vb'].median(),
      '| hl_M 2027', d['hl_M__vb'].median(), 'in-window', b['hl_M__vb'].median(),
      '| corr in-window vs 2027 th_M_1', round(b['th_M_1'].corr(b['y27__th_M_1']), 3))
