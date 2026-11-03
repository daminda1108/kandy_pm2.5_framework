### The regulatory station in Kandy city {#s-cea-reference}

The national regulatory authority operates an automated monitoring station in the centre of Kandy,
one of two such stations in the country. Its record was requested formally during this work and
access was granted in principle, subject to an agreement that had not been concluded by the time
of writing ({{ref:s-data-requested-but-obtained}}). The authority's public platform, however, serves
the station's daily and hourly means for the whole period, and the comparison below uses those
public values [@CEA2026AirShare]; any underlying record released under the formal agreement may
differ from them. Every result in this thesis that rests on the station's record, including the
level of the delivered field, its daily cycle and the width of its interval, is therefore
provisional until the agreement is concluded. The station's record from January 2019 to June 2021 is used to set the field's
level, below; only its later record is independent of the model. It is the only record at Kandy from
a regulatory instrument, although the platform does not state the measurement method. The station reported PM2.5 on {{claim:cea.days}} days between 2019 and 2023. It did not
operate from mid-2021 to late 2022, so 2021 and 2022 are represented by a few months each. The
analysis is exploratory and was added after the rest of the model had been fixed.

{{tbl:T3_cea}}

**The level, as first built.** Before this record was used, the field took its annual level directly
from the satellite surface. Over all reporting days the station's mean is {{claim:cea.sat.all.obs_mean}}
and that field at the station's cell {{claim:cea.sat.all.model_mean}}, so it read
{{claim:cea.sat.all.bias_pct}} per cent above the station. The excess held in every year except
2022, whose {{claim:cea.sat.2022.n}} reporting days fall in the high season at the end of the year:
{{claim:cea.sat.2019.bias_pct}} and {{claim:cea.sat.2020.bias_pct}} per cent in the two full years
and {{claim:cea.sat.2023.bias_pct}} per cent in 2023. The field with the dispersion step, before it
was removed, read {{claim:cea.disp.all.bias_pct}} per cent above the station.

**The timing.** The level does not affect the timing, which is the same in every version of the
field. The daily correlation is {{claim:cea.del.all.r}}, against
{{claim:cea.bench.r}} for the station's own calendar-month climatology. Once each month's mean is
removed from both series, the daily correlation is {{claim:cea.del.anomaly_daily_r}}, so the field
follows the station's day-to-day sequence within the month, more closely than at the
research organisation's station ({{ref:s-kandy-daily-record}}). Across the twelve calendar months the
correlation is {{claim:cea.del.climatology_r}}. On the {{claim:cea.del.sensors_absent.n}} days when the
city's two low-cost sensors were not reporting, the daily correlation is
{{claim:cea.del.sensors_absent.r}}; on the {{claim:cea.del.sensors_reported.n}} days when they were, it
is {{claim:cea.del.sensors_reported.r}}. Agreement with this record therefore does not depend on the
anchor sensors being present.

**Where the excess enters.** On the {{claim:ceaatt.days}} days on which both the station and the
Akurana low-cost sensor reported, the station's mean is {{claim:ceaatt.mean.obs}}. The corrected
sensor record, which the temporal anchor is trained on, reads {{claim:ceaatt.mean.akurana}}
({{claim:ceaatt.pct.akurana}} per cent relative to the station) and follows the station closely, at a daily correlation of
{{claim:ceaatt.r.akurana}}. The basin anchor after its yearly re-anchoring to the satellite level
reads {{claim:ceaatt.mean.T_basin}} ({{claim:ceaatt.pct.T_basin}} per cent above), and the field at the
station's cell {{claim:ceaatt.mean.delivered}} ({{claim:ceaatt.pct.delivered}} per cent above). The
satellite level at the city's cell exceeds the station's annual mean by
{{claim:ceaatt.vand.2019.pct}}, {{claim:ceaatt.vand.2020.pct}} and {{claim:ceaatt.vand.2023.pct}} per
cent in the three years the station covers well. The excess therefore enters at the step that sets
the anchor's annual level from the satellite surface, not in the low-cost sensor record and not in
the spatial pattern. It also corroborates the sensors' calibration: the corrected Akurana record
sits within a few per cent of a regulatory instrument. The ratio of the station to the ridge sensor
at Hantana is {{claim:ceaatt.ratio.hantana.2019_2023}} before 2024 and
{{claim:ceaatt.ratio.hantana.2024_2026}} after it, on only {{claim:ceaatt.ratio.hantana.2024_2026.n}}
days, so there is no sign that the station's record shifted between the uploaded sets in which the
platform holds it, although the later check is thin.

**Re-anchoring the level, with a held-out check.** Because the excess enters at one identifiable step,
it can be corrected there without touching the rest of the chain. The annual satellite level is
multiplied by a single factor, fitted as the ratio of the station's mean to the field's over the
station's first {{claim:ceabeta.days}} reporting days, January 2019 to June 2021. The factor is
{{claim:ceabeta.beta}} (95 per cent interval {{claim:ceabeta.lo}} to {{claim:ceabeta.hi}}, from a
bootstrap over its {{claim:ceabeta.months}} months). It scales the temporal anchor and the background
together, so the spatial pattern is unchanged and the local fraction moves only through the
background's fixed marine floor, and it is applied as a
multiplication because a fixed downward shift of that size drove the cleanest hours below zero. The
station's later record, October 2022 to 2023, was not used and serves as the check. On those
{{claim:ceasplit.days}} held-out days the re-anchored field differs from the station by
{{claim:ceasplit.bias_re}} per cent ({{claim:ceasplit.bias_re.lo}} to {{claim:ceasplit.bias_re.hi}}),
against {{claim:ceasplit.bias_sat}} per cent ({{claim:ceasplit.bias_sat.lo}} to
{{claim:ceasplit.bias_sat.hi}}) for the field at the satellite level, and its daily error is
{{claim:ceasplit.rmse_change}} per cent different ({{claim:ceasplit.rmse_change.lo}} to
{{claim:ceasplit.rmse_change.hi}}). The pooled figure hides errors of opposite
sign: the re-anchored field reads {{claim:cea.del.2022.bias_pct}} per cent in the short 2022 window
and {{claim:cea.del.2023.bias_pct}} per cent in 2023, so it is not shown to be accurate year by year,
and the interval on the change in daily error includes no improvement. The factor that would match
the satellite level to the station in a single year ranges from {{claim:ceayear.factor_min}} to
{{claim:ceayear.factor_max}} across the five years, so one factor corrects the multi-year mean while
any single year's level remains uncertain by roughly fifteen per cent either way. The held-out record covers
only {{claim:ceasplit.months}} months, so the check points in the right direction without excluding
the satellite level. The factor is also fitted at one point, the station's cell, and applied to the
whole basin, so it carries the assumption that the modelled relation between that cell and the basin
mean is right; the spatial pattern that sets that relation is not validated
({{ref:s-spatial-contrast-lost}}). The result is therefore a provisional basin-level correction
anchored to one regulatory station, conditional on the modelled site-to-cell relation, and a
held-out temporal check; it is not an independent measurement of the basin mean. The delivered field is the
re-anchored one ({{tbl:T3_cea}} shows both).

**Against simpler estimates.** A correlation with the station says how closely the field follows it,
not whether the model was needed to get there. On the {{claim:ceabase.days}} held-out days the field
was therefore compared with three estimates that need no model, each given the same calibration
data. The first is the station's own calendar-month means over January 2019 to June 2021; the other
two are the GEOS-CF and CAMS composition forecasts at Kandy, each scaled to the station over the
same window. The comparison and
its decision rule were written down before it was run. The field's daily correlation,
{{claim:ceabase.field.r}}, is far above the climatology's {{claim:ceabase.clim.r}} and level with
scaled CAMS ({{claim:ceabase.cams.r}}); within the month it is the best of the four
({{claim:ceabase.field.anom_r}}, against {{claim:ceabase.cams.anom_r}} for CAMS). By squared daily
error, the measure the rule named, it beats none of them. Its advantage over the climatology is
{{claim:ceabase.vs_clim.mean}} ({{claim:ceabase.vs_clim.lo}} to {{claim:ceabase.vs_clim.hi}})
squared micrograms per cubic metre, and over scaled CAMS {{claim:ceabase.vs_cams.mean}}
({{claim:ceabase.vs_cams.lo}} to {{claim:ceabase.vs_cams.hi}}), with intervals from a bootstrap over
weeks. The two readings differ because the field keeps the station's full day-to-day amplitude
while the simpler estimates are damped, and at similar correlation a damped series always has the
smaller squared error. Under the rule written in advance the field shows no day-to-day skill beyond
the season on these days, and it is described here as following the station about as well as a
scaled reanalysis, better within the month. CAMS is also one of the anchor's predictors, so the
two are not independent ({{tbl:T3_baselines}}).

{{tbl:T3_baselines}}

**The spatial pattern at the station.** With the local pattern set to one everywhere the field
reduces exactly to the temporal anchor, so the station also measures what the pattern contributes
at the one place it can be checked. The pattern raises the station's cell
{{claim:ceauni.lift_pct}} per cent above the basin mean. On the held-out days the daily correlation
is {{claim:ceauni.held.cell_r}} with the pattern and {{claim:ceauni.held.uniform_r}} without it, and
the pattern's squared-error advantage is {{claim:ceauni.held.adv.mean}}
({{claim:ceauni.held.adv.lo}} to {{claim:ceauni.held.adv.hi}}). At this station the assumed pattern
adds nothing detectable. That is one site, and it is not a test of the pattern across the city.

The same holds for the strength of the terrain confinement, the one parameter of the pattern that
sets how strongly the valley floor accumulates at night ({{ref:s-spatial-pattern}}). In a controlled
experiment written down before it was scored, the field was rebuilt with the confinement strength
set to zero and to {{claim:kap.kmax_over_prior}} times its prior value, everything else held fixed,
and the rebuild at the prior reproduces the delivered field exactly. At the station nothing moves.
The held-out daily correlation is {{claim:kap.k0.cea_r}} with no confinement,
{{claim:kap.k15.cea_r}} at the prior and {{claim:kap.k45.cea_r}} at the strongest setting, and neither
paired difference in daily error excludes zero: against the prior, the squared daily error changes
by {{claim:kap.k0.paired.mean}} ({{claim:kap.k0.paired.lo}} to {{claim:kap.k0.paired.hi}}) with no
confinement and by {{claim:kap.k45.paired.mean}} ({{claim:kap.k45.paired.lo}} to
{{claim:kap.k45.paired.hi}}) at the strongest setting, in squared micrograms per cubic metre. The map changes. At night the ratio between the
ninetieth- and tenth-percentile cells rises from {{claim:kap.k0.night_contrast}} to
{{claim:kap.k15.night_contrast}} and {{claim:kap.k45.night_contrast}}. Over the year it rises from
{{claim:kap.k0.annual_contrast}} to {{claim:kap.k15.annual_contrast}} and
{{claim:kap.k45.annual_contrast}}. The population-weighted exposure stays between
{{claim:kap.k0.expo_uplift}} and {{claim:kap.k45.expo_uplift}} per cent above the area mean, and the
model at the published low-cost site reads {{claim:kap.attan_lo}} to {{claim:kap.attan_hi}} per cent
against it throughout. The station therefore cannot constrain the confinement strength, and the
map's contrast, above all at night, is a property of that prior rather than of the data.

**After 2023.** The software extends the field to 2024 to 2026 without a satellite surface for
those years ({{ref:a-scope}}); the station allows that extension its only check. On the {{claim:ceaext.days}} days the station reported, mostly in
the high season, the extension, which inherits the re-anchored level, differs from the station's mean by
{{claim:ceaext.all.bias_pct}} per cent, reading low,
with a daily correlation of {{claim:ceaext.all.r}} and {{claim:ceaext.monthly_r}} for monthly means;
within the month the correlation is {{claim:ceaext.anomaly_daily_r}}. The station's own calendar
climatology reaches {{claim:ceaext.bench.r}} over the same days, so the extension tracks the days
better than the season alone. That skill comes from the island's monitoring network, whose daily
signal now sets the extension's day-to-day timing, scaled on 25 of these station days; the
comparison is therefore not fully independent. The station's hourly cycle over these years has the same shape
as before, with a morning peak {{claim:ceaext.hourly.station.peak07_over_midday}} times midday and
nights at {{claim:ceaext.hourly.station.night_over_midday}} of it; the extension exaggerates the
morning peak ({{claim:ceaext.hourly.production.peak07_over_midday}}), while its nights, which
inherit the station-fitted cycle of the anchored years, match
({{claim:ceaext.hourly.production.night_over_midday}}). The station reads much higher in these years than before 2023, while the
model's level does not rise, and the re-anchoring makes the gap larger. Whether the rise is real or
a change in the station's record cannot be settled from the platform: the ratio to the Hantana
sensor is stable, but on only {{claim:ceaatt.ratio.hantana.2024_2026.n}} days. The extension is not
otherwise used in this thesis, and the re-anchoring is not supported beyond 2023.

**The daily cycle.** The station's hourly record, {{claim:cea.hourly.hours}} hours, is the first
reference against which the shape of the daily cycle can be checked. The platform's timestamps
follow two conventions: the records uploaded in batches for 2019 to mid-2025 are stamped in universal
time, and the live feed from September 2025 in local time. This was established from the gases. Ozone,
which peaks in the early afternoon, peaks at {{claim:cea.hourly.o3_peak_hour}} local time once the
batch records are shifted by five and a half hours, and the carbon monoxide cycle of the live feed
matches that of the batches only without the shift. Every hourly comparison uses the corrected
times. The
station's cycle had the timing of the anchor as first delivered, which took its daily shape from the
two low-cost sensors: its highest hour is {{claim:cea.hourly.station.max_hour}} in the morning, with
a second peak in the evening and a dip around midday, and the morning peak is
{{claim:cea.hourly.station.peak07_over_midday}} times the midday level, against
{{claim:cea.hourly.before_f137.peak07_over_midday}} in that anchor and
{{claim:cea.hourly.hourly_rh.peak07_over_midday}} under the hourly-humidity correction
({{ref:s-rh-scenario}}). The night was different. At the station the deep night is the daily
minimum, at {{claim:cea.hourly.station.night_over_midday}} of the midday level, whereas the
sensor-shaped anchor, on the same hours, ran {{claim:cea.hourly.before_f137.night_over_midday}} times
midday at night and the hourly-humidity scenario {{claim:cea.hourly.hourly_rh.night_over_midday}}.
The nights were too high by more than either humidity correction accounts for, and the excess
belonged to the calibration record rather than to the model's predictors, because the anchor's daily
shape is inherited from the sensors through the amplitude correction ({{ref:s-temporal-anchor}}).

**Correcting the daily cycle.** The shape was therefore refitted to the station in the same way as
the level: one factor for each local hour, chosen so that the field at the station's cell reproduces
the station's mean daily cycle over January 2019 to June 2021, with the later record held back. The
step was adopted under a rule written before the later years were scored: on those years the hourly
error had to fall, the error of the night-to-midday ratio had to halve, and the daily correlation
could not fall by more than two hundredths. All three held. On the held-out hours, comparing the
field at the station's cell before and after, the correlation of the mean daily cycles rises from
{{claim:dcs.fect.held.diurnal_clim_r}} to {{claim:dcs.cea.held.diurnal_clim_r}}, the
night-to-midday ratio moves from {{claim:dcs.fect.held.night_midday_model}} to
{{claim:dcs.cea.held.night_midday_model}} against the station's
{{claim:dcs.cea.held.night_midday_obs}}, the hourly correlation from
{{claim:dcs.fect.held.hourly_r}} to {{claim:dcs.cea.held.hourly_r}} and the hourly error from
{{claim:dcs.fect.held.hourly_rmse}} to {{claim:dcs.cea.held.hourly_rmse}} micrograms per cubic
metre, while the daily correlation is unchanged ({{claim:dcs.fect.held.daily_r}} and
{{claim:dcs.cea.held.daily_r}}). A variant with separate factors for the south-west monsoon scored
better still on the hourly error ({{claim:dcs.ceas.held.hourly_rmse}}) but had been named in advance
as a sensitivity and was not adopted. The delivered anchor, rebuilt with the step, runs
{{claim:cea.hourlyho.production.night_over_midday}} times midday at night on the station's held-out
hours, against {{claim:cea.hourlyho.station.night_over_midday}} at the station and
{{claim:cea.hourlyho.before_f137.night_over_midday}} before the refit; its morning peak is
{{claim:cea.hourlyho.production.peak07_over_midday}} times midday against the station's
{{claim:cea.hourlyho.station.peak07_over_midday}}, slightly shallower than the
{{claim:cea.hourlyho.before_f137.peak07_over_midday}} it had before. The low-cost sensors still set
the seasonal cycle. Two consequences follow. The anchor no longer reproduces the sensors' own daily
cycle, whose nights run {{claim:dcs.fect_record_night_midday}} times midday. And because the
coherence cap reads each day's lowest hour, lower nights lower the background, so the local fraction
rises from {{claim:dcs.fect.f}} to {{claim:partition.f}}.

**What it changes.** Before this record was available, the external records at Kandy bracketed the
field and the level was reported as open. The regulatory record showed the satellite level about a
quarter too high at the city centre, located the excess in the satellite surface rather than in the
low-cost calibration, and allowed it to be corrected with a check on years not used for the fit. The
delivered level is therefore set by one regulatory station through a single factor, and its
uncertainty is that factor's interval, roughly a tenth either way, together with whatever the
station's undocumented method and siting contribute. The cost is independence: the station is now an
input for 2019 to mid-2021, where it sets the level, the shape of the daily cycle and the width of the
interval, and only its later record remains a check of all three. The authority's conditions for
academic use of its data are acknowledged in {{ref:s-data-requested-but-obtained}}.
