## Evaluation against the regulatory station {#s-cea-reference}

The Central Environmental Authority operates an automated monitoring station in the centre of
Kandy, one of two such stations in the country and the only regulatory instrument in the city. It
reported PM2.5 on {{claim:cea.days}} days between 2019 and 2023. This section evaluates the field
against it. The station's record was requested formally and access was granted in principle,
subject to an agreement that had not been concluded at the time of writing
({{ref:s-data-requested-but-obtained}}). The comparison uses the daily and hourly means served by
the Authority's public platform [@CEA2026AirShare]; a record released under the agreement may differ
from them. Every result in this section is therefore provisional until the agreement is concluded.
The platform does not state the station's measurement method.

### How the record is divided {#s-cea-split}

The station's record does two jobs, and they are kept apart in time. Its record from January 2019 to
June 2021 is an input: it sets the field's level, the shape of its daily and weekly cycles and the
width of its interval (each described below). The station then did not operate from July 2021 to
September 2022. Its record from October 2022 to August 2023, {{claim:ceasplit.days}} days in
{{claim:ceasplit.months}} months, was not used for any fitting and is the one independent test of the
delivered field at Kandy. Every step fitted to the station was adopted under a rule written down
before the later record was scored.

The test window has a limitation that the fitting window does not. Relative to the newer release of
the satellite surface (V6.GL.03, which extends to 2024), the station read {{claim:ceastep.ratio}} times
higher after its restart than before it (95 per cent interval {{claim:ceastep.lo}} to
{{claim:ceastep.hi}}, from monthly means). That release does not show a corresponding rise, so the
step may belong to the station: a change of instrument,
calibration or inlet at the restart would produce it. Whether anything changed is one of the
questions put to the Authority. Until it is answered, the held-out record tests the field against a
station that may not be the same instrument as the one that calibrated it. The field itself takes its
level from the earlier release (V6.GL.02.04), whose 2023 level is higher than the newer one's, so the
two releases disagree in exactly the year that carries most of the test.

The platform's timestamps follow two conventions. The records uploaded in batches for 2019 to
mid-2025 are stamped in universal time, and the live feed from September 2025 in local time. This was
established from the gases: ozone, which peaks in the early afternoon, peaks at
{{claim:cea.hourly.o3_peak_hour}} local time once the batch records are shifted by five and a half
hours, and the carbon monoxide cycle of the live feed matches that of the batches only without the
shift. Every hourly comparison uses the corrected times.

{{tbl:T3_cea}}

### Level {#s-cea-level}

The field's annual level comes from the satellite surface of van Donkelaar and colleagues
({{ref:s-temporal-anchor}}). Taken directly, that level reads high at the station: over all
reporting days the station's mean is {{claim:cea.sat.all.obs_mean}} micrograms per cubic metre and the
field at its cell {{claim:cea.sat.all.model_mean}}, {{claim:cea.sat.all.bias_pct}} per cent above. The
excess enters at the satellite step. On the {{claim:ceaatt.days}} days on which both the station and the
Akurana low-cost sensor reported, the station's mean is {{claim:ceaatt.mean.obs}}; the corrected sensor
record, on which the temporal anchor is trained, reads {{claim:ceaatt.mean.akurana}}
({{claim:ceaatt.pct.akurana}} per cent) at a daily correlation of {{claim:ceaatt.r.akurana}}, while the
anchor after its yearly scaling to the satellite level reads {{claim:ceaatt.mean.T_basin}}
({{claim:ceaatt.pct.T_basin}} per cent). The satellite level at the city's cell exceeds the station's
annual mean by {{claim:ceaatt.vand.2019.pct}}, {{claim:ceaatt.vand.2020.pct}} and
{{claim:ceaatt.vand.2023.pct}} per cent in the three years the station covers well. The low-cost
calibration is therefore corroborated against a regulatory instrument, and the excess lies in the
satellite surface.

The delivered field corrects it at that step. The annual satellite level is multiplied by a single
factor, the ratio of the station's mean to the field's over the {{claim:ceabeta.days}} reporting days
of the fitting window: {{claim:ceabeta.beta}} (95 per cent interval {{claim:ceabeta.lo}} to
{{claim:ceabeta.hi}}, from a bootstrap over its {{claim:ceabeta.months}} months). The factor scales the
temporal anchor and the background together, so the spatial pattern is unchanged, and it is applied
as a multiplication because a fixed downward shift of the same size drove the cleanest hours below
zero.

On the held-out days the re-anchored field differs from the station by {{claim:ceasplit.bias_re}} per
cent ({{claim:ceasplit.bias_re.lo}} to +{{claim:ceasplit.bias_re.hi}}), against
{{claim:ceasplit.bias_sat}} per cent ({{claim:ceasplit.bias_sat.lo}} to +{{claim:ceasplit.bias_sat.hi}})
at the satellite level, and its daily error changes by {{claim:ceasplit.rmse_change}} per cent
({{claim:ceasplit.rmse_change.lo}} to +{{claim:ceasplit.rmse_change.hi}}). The pooled figure hides
errors of opposite sign: the field reads {{claim:cea.del.2022.bias_pct}} per cent in the short 2022
window and +{{claim:cea.del.2023.bias_pct}} per cent in 2023. The factor that would match the
satellite level to the station in a single year ranges from {{claim:ceayear.factor_min}} to
{{claim:ceayear.factor_max}}, so one factor corrects the multi-year mean while any single year's level
remains uncertain by roughly fifteen per cent either way. The held-out window is short, follows the
station's restart, and does not exclude the uncorrected satellite level. The factor is also fitted at
one cell and applied to the whole basin, so it assumes that the modelled relation between that cell
and the basin mean is right, which the spatial pattern sets and which is not validated
({{ref:s-spatial-contrast-lost}}). The delivered level is therefore a provisional correction anchored
to one regulatory station, not an independent measurement of the basin mean.

### Day-to-day agreement {#s-cea-daily}

The daily correlation is the same at either level, because a single factor does not change the
sequence of days. Over all reporting days it is {{claim:cea.del.all.r}}, against
{{claim:cea.bench.r}} for the station's own calendar-month climatology, and
{{claim:cea.del.anomaly_daily_r}} once each month's mean is removed from both series. Agreement does
not depend on the low-cost sensors being present: the correlation is
{{claim:cea.del.sensors_absent.r}} on the {{claim:cea.del.sensors_absent.n}} days when neither sensor
reported and {{claim:cea.del.sensors_reported.r}} on the {{claim:cea.del.sensors_reported.n}} days
when at least one did.

A correlation shows how closely the field follows the station, not whether a model was needed to get
there. On the {{claim:ceabase.days}} held-out days the field was compared with three estimates that
need no model, each given the same calibration data: the station's own calendar-month means over the
fitting window, and the GEOS-CF and CAMS composition forecasts at Kandy, each scaled to the station
over the same window. The comparison and its decision rule were written down before it was run. The
field's daily correlation, {{claim:ceabase.field.r}}, is far above the climatology's
{{claim:ceabase.clim.r}} and close to scaled CAMS ({{claim:ceabase.cams.r}}); within the month it is
the highest of the four ({{claim:ceabase.field.anom_r}}, against {{claim:ceabase.cams.anom_r}} for
CAMS). By squared daily error, the measure the rule named, it beats none of them: its advantage over
the climatology is {{claim:ceabase.vs_clim.mean}} ({{claim:ceabase.vs_clim.lo}} to
+{{claim:ceabase.vs_clim.hi}}) squared micrograms per cubic metre and over scaled CAMS
{{claim:ceabase.vs_cams.mean}} ({{claim:ceabase.vs_cams.lo}} to +{{claim:ceabase.vs_cams.hi}}), with
intervals from a bootstrap over weeks. The two measures disagree because the field keeps the full
day-to-day amplitude while the simpler estimates are damped, and at similar correlation a damped
series has the smaller squared error. Most of the field's excess error is seasonal: its swing between
the wet and dry seasons is larger than the station's, a defect discussed in {{ref:a-discussion}}. Under the rule
written in advance the field shows no day-to-day skill beyond the season on these days. It follows
the station about as well as a scaled reanalysis, and better within the month. CAMS is also one of
the anchor's predictors, so the two are not independent.

{{tbl:T3_baselines}}

### Daily and weekly cycles {#s-cea-cycles}

The station's hourly record, {{claim:cea.hourly.hours}} hours, is the only reference at Kandy for the
shape of the day. Its highest hour is {{claim:cea.hourly.station.max_hour}} in the morning, with a
second peak in the evening and a dip around midday; the morning peak is
{{claim:cea.hourly.station.peak07_over_midday}} times the midday level, and the deep night is the
daily minimum, at {{claim:cea.hourly.station.night_over_midday}} of the 14:00 level (the night here and
below is the mean of the hours beginning 00 to 04 local time). An anchor that takes its
daily shape from the two low-cost sensors gets the timing right but not the night: on the same hours
it ran {{claim:cea.hourly.before_f137.night_over_midday}} times midday at night. The excess belongs
to the sensor record, which the anchor inherits through its amplitude correction
({{ref:s-temporal-anchor}}), and it is larger than either humidity correction of the sensors accounts
for ({{ref:s-rh-scenario}}).

The delivered anchor therefore takes its daily shape from the station: one factor for each local hour,
fitted so that the field at the station's cell reproduces the station's mean daily cycle over the
fitting window. The rule for adopting it, written before the later record was scored, required the
hourly error to fall, the error of the night-to-midday ratio to halve, and the daily correlation to
fall by no more than two hundredths. All three held. On the held-out hours the correlation of the
mean daily cycles rises from {{claim:dcs.fect.held.diurnal_clim_r}} to
{{claim:dcs.cea.held.diurnal_clim_r}}, the hourly correlation from {{claim:dcs.fect.held.hourly_r}} to
{{claim:dcs.cea.held.hourly_r}} and the hourly error falls from {{claim:dcs.fect.held.hourly_rmse}} to
{{claim:dcs.cea.held.hourly_rmse}} micrograms per cubic metre, while the daily correlation is
unchanged ({{claim:dcs.fect.held.daily_r}} and {{claim:dcs.cea.held.daily_r}}). On the held-out hours
the delivered anchor's night (the mean of the hours beginning 00 to 04 local time) runs
{{claim:cea.hourlyho.production.night_over_midday}} times its 14:00 hour against the station's
{{claim:cea.hourlyho.station.night_over_midday}}, and its 07:00 peak is {{claim:cea.hourlyho.production.peak07_over_midday}} times midday against
{{claim:cea.hourlyho.station.peak07_over_midday}}. A variant with separate factors for the south-west
monsoon scored better on hourly error ({{claim:dcs.ceas.held.hourly_rmse}}) but had been named in
advance as a sensitivity and was not adopted. The seasonal cycle is still set by the low-cost sensors.
Because the background reads each day's lowest hour, lower nights lower the background, and the
local fraction rises from {{claim:dcs.fect.f}} to {{claim:partition.f2}} with this step.

The week has a rhythm of its own. Sundays, public holidays (including the monthly Poya day) and
Saturdays differ from working days most in the morning, when traffic and commuting set the
local increment. The delivered field carries one factor for each type of day and time band, fitted at
the station over the fitting window; the rest-day morning factor is {{claim:wk.rest_morning}} of a
working day. On the held-out hours the error of the field's profile by type of day and time band
falls from {{claim:wk.held_rms_old}} to {{claim:wk.held_rms_new}} (root-mean-square logarithmic error),
and no annual mean moves by more than {{claim:wk.annual_change_max}} per cent.

### The interval {#s-interval-calibration}

The interval is nominal at ninety per cent, not guaranteed at it: conformal calibration earns its
coverage under exchangeability [@Vovk2005; @Angelopoulos2023], which strongly dependent environmental
series do not satisfy, so the station provides an empirical check, not a confirmation of a
theoretical property. Built from the anchor's conformal quantiles alone, the interval contained
{{claim:ceaiv0.held.coverage}} per cent of the station's held-out hours. The misses fell on both
sides, {{claim:ceaiv0.held.below}} per cent below and {{claim:ceaiv0.held.above}} per cent above,
around a median offset of only {{claim:ceaiv0.held.offset}} micrograms per cubic metre, and removing
that offset left coverage at {{claim:ceaiv0.held.recentred}} per cent: the interval was too narrow,
not misplaced, and its half-widths needed to grow by a factor of {{claim:ceaiv0.held.k90}}. Averaging
over three hours, which damps the instrument's own hour-to-hour noise, raised coverage only to
{{claim:ceaiv0.held.h3.coverage}} per cent, so the shortfall is not measurement noise.

The delivered interval is widened by a factor of {{claim:iw.k}} on the spread of the temporal anchor,
fitted on the station's hours in the fitting window together with the refitted daily cycle, which on
its own raised held-out coverage to {{claim:iw.unwidened.held.coverage}} per cent. On the held-out
hours the delivered interval contains {{claim:ceaiv.held.coverage}} per cent, missing
{{claim:ceaiv.held.below}} per cent below and {{claim:ceaiv.held.above}} per cent above; it contains
{{claim:ceaiv.held.daily.coverage}} per cent of daily means, a figure that averages hourly quantiles
and so overstates what a properly constructed daily interval would earn. The pooled coverage hides
where the interval fails. In the south-west monsoon it contains {{claim:ceaiv.held.JJA.coverage}} per
cent of hours, and on the {{claim:ceaiv.held.above35.n}} held-out hours when the station read above
35 micrograms per cubic metre {{claim:ceaiv.held.above35.coverage}} per cent, every miss lying above
the interval. These splits condition on the observed value, so they locate the failure without
measuring coverage, but they show the interval is too narrow on pollution episodes, the hours that
matter most for exposure. The mean hourly width at the station grows from {{claim:ceaiv0.held.width}}
to {{claim:ceaiv.held.width}} micrograms per cubic metre. Part of what the factor absorbs is the
difference between a point and a kilometre cell, which the model underestimates
({{ref:s-external-identification-representativeness-error}}), so the interval is sized for a point
like the station and is conservative for the mean of a cell.

The interval is also incomplete. Its width comes from the anchor's conformal quantiles and the spread
of the local pattern, and the background enters through a fixed band. It omits the uncertainty of the
confinement strength, the local fraction, the emission proxy and the sensor calibration slope
({{ref:s-comparing-areal-model-point}}), so even near-nominal coverage at the station understates the
uncertainty of the field elsewhere.

### The spatial pattern at the station {#s-cea-pattern}

With the local pattern set to one everywhere, the field reduces exactly to the temporal anchor, so
the station also measures what the pattern contributes at the one place where it can be checked. The
pattern raises the station's cell {{claim:ceauni.lift_pct}} per cent above the basin mean. On the
held-out days the daily correlation is {{claim:ceauni.held.cell_r}} with the pattern and
{{claim:ceauni.held.uniform_r}} without it, and the pattern's squared-error advantage is
{{claim:ceauni.held.adv.mean}} ({{claim:ceauni.held.adv.lo}} to +{{claim:ceauni.held.adv.hi}}). At
this station the assumed pattern adds nothing detectable. That is one site, and it does not test the
pattern across the city.

The same holds for the strength of the terrain confinement, the parameter that sets how strongly the
valley floor accumulates at night ({{ref:s-spatial-pattern}}). In a controlled experiment written
down before it was scored, the field was rebuilt with the confinement set to zero and to
{{claim:kap.kmax_over_prior}} times its prior value, everything else fixed; the rebuild at the prior
reproduces the delivered field exactly. The held-out daily correlation is {{claim:kap.k0.cea_r}} with
no confinement, {{claim:kap.k15.cea_r}} at the prior and {{claim:kap.k45.cea_r}} at the strongest
setting, and neither paired difference excludes zero: against the prior, the squared daily error
changes by {{claim:kap.k0.paired.mean}} ({{claim:kap.k0.paired.lo}} to {{claim:kap.k0.paired.hi}})
with no confinement and by {{claim:kap.k45.paired.mean}} ({{claim:kap.k45.paired.lo}} to
{{claim:kap.k45.paired.hi}}) at the strongest setting, in squared micrograms per cubic metre. The map
changes. The night-time ratio between the ninetieth- and tenth-percentile cells rises from
{{claim:kap.k0.night_contrast}} to {{claim:kap.k15.night_contrast}} and
{{claim:kap.k45.night_contrast}}, the annual ratio from {{claim:kap.k0.annual_contrast}} to
{{claim:kap.k15.annual_contrast}} and {{claim:kap.k45.annual_contrast}}, and the population-weighted
exposure stays between {{claim:kap.k0.expo_uplift}} and {{claim:kap.k45.expo_uplift}} per cent above
the area mean. The station cannot constrain the confinement, and the map's contrast, above all at
night, is a property of the prior.

### After 2023 {#s-cea-extension}

The software extends the field to 2024 to 2026 without a satellite surface for those years
({{ref:a-scope}}). It inherits the re-anchored level and takes its day-to-day timing from the island's
regional monitoring network, scaled on 25 of the station's days. On the {{claim:ceaext.days}} days the
station reported, mostly in the high season, the extension reads {{claim:ceaext.all.bias_pct}} per
cent against the station's mean, with a daily correlation of {{claim:ceaext.all.r}},
{{claim:ceaext.monthly_r}} for monthly means and {{claim:ceaext.anomaly_daily_r}} within the month,
against {{claim:ceaext.bench.r}} for the station's own calendar climatology. The day-to-day timing
from the network therefore carries information beyond the season, although the comparison is not
fully independent. The level does not hold: the station reads much higher in these years than before
2023 while the extension does not, consistent with the step at the station's restart described above.
The station's hourly cycle has the same shape as before, a morning peak
{{claim:ceaext.hourly.station.peak07_over_midday}} times midday and nights at
{{claim:ceaext.hourly.station.night_over_midday}}; the extension matches the nights
({{claim:ceaext.hourly.production.night_over_midday}}) and exaggerates the morning peak
({{claim:ceaext.hourly.production.peak07_over_midday}}). The extension is not otherwise used in this
thesis, and its level is not supported after 2023.
