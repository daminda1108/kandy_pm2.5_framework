Table: The field against estimates that need no model, on the regulatory station's held-out days

| estimate | daily correlation | within-month correlation | daily RMSE (micrograms per cubic metre) | field's squared-error advantage (95 per cent interval) |
|---|---|---|---|---|
| delivered field | {{claim:ceabase.field.r}} | {{claim:ceabase.field.anom_r}} | {{claim:ceabase.field.rmse}} | — |
| station calendar-month climatology | {{claim:ceabase.clim.r}} | {{claim:ceabase.clim.anom_r}} | {{claim:ceabase.clim.rmse}} | {{claim:ceabase.vs_clim.mean}} ({{claim:ceabase.vs_clim.lo}} to {{claim:ceabase.vs_clim.hi}}) |
| GEOS-CF, scaled to the station | {{claim:ceabase.geoscf.r}} | {{claim:ceabase.geoscf.anom_r}} | {{claim:ceabase.geoscf.rmse}} | {{claim:ceabase.vs_geoscf.mean}} ({{claim:ceabase.vs_geoscf.lo}} to {{claim:ceabase.vs_geoscf.hi}}) |
| CAMS, scaled to the station | {{claim:ceabase.cams.r}} | {{claim:ceabase.cams.anom_r}} | {{claim:ceabase.cams.rmse}} | {{claim:ceabase.vs_cams.mean}} ({{claim:ceabase.vs_cams.lo}} to {{claim:ceabase.vs_cams.hi}}) |

Held-out days October 2022 to August 2023. Every estimate takes its level from the station's record of January 2019 to June 2021 only. A positive advantage means the field's squared daily error is smaller; intervals from a moving-block bootstrap over weeks. The comparison and its decision rule were written down before it was run. Provisional until the authority's agreement for academic use is concluded.
