## Discussion {#a-discussion}

The results sort the field into statements of different standing, and the sorting is the main thing
this study establishes about Kandy. The discussion takes the timing, the level, the spatial pattern
and the partition in turn, then what Kandy should measure next and how far the comparison of station
types behind that recommendation can be trusted.

**Supported in timing, wrong in seasonal amplitude.** The timing of the field's seasonal and daily
behaviour is supported from three directions; the size of its seasonal swing is not. The construction that produces it transfers between monitored valley and basin cities
when their own observations are withheld ({{ref:s-model-across-ten-cities}}). Its temporal anchor,
placed on the ladder, follows the withheld daily city mean at a correlation of
{{claim:v2.km.reco.unio.K2_r.median}} where its anchor stations observed the period, though only
{{claim:v2.km.pros.unio.K2_r.median}} where they did not, so the day-to-day sequence at Kandy is
best supported on the days its sensors reported ({{ref:s-kandy-model-rung}}). At Kandy itself the
daily record of the national research organisation, recovered for 2021 and 2022, supports the
seasonal shape (correlation {{claim:nbrod.climatology_r}} across the twelve calendar months) but
not the day-to-day sequence (correlation {{claim:nbrod.anomaly_daily_r}} within months), and the
field misses the year 2022 almost entirely ({{ref:s-kandy-daily-record}}).

The regulatory station shows where the seasonal cycle goes wrong. On its held-out record the ratio of
the highest to the lowest monthly mean is {{claim:season.ho.obs_maxmin}} at the station and
{{claim:season.ho.field_maxmin}} in the field, and that excess, not the day-to-day sequence, is most
of the field's held-out error ({{ref:s-cea-daily}}). The cause lies in the construction. The anchor's
seasonal swing is sharpened to the two low-cost sensors' climatology, which is fixed, whereas the
station's swing changes from year to year, from {{claim:season.2019.obs_maxmin}} in 2019 to
{{claim:season.ho.obs_maxmin}} in the held-out window. The sensors may also overstate it: a
low-cost sensor of the same kind near a reference monitor in Colombo, with its readings converted the
same way, swung about twice as much between seasons as the reference. An exploratory test points to a remedy. With the local
increment made aseasonal, so that the season is carried by the background and varies with each year's
regional composition, the level-free daily error falls in all {{claim:season.v3.periods}} periods
of the station's record (pooled advantage {{claim:season.v3.adv}}, {{claim:season.v3.adv_lo}} to
{{claim:season.v3.adv_hi}}), and the held-out swing becomes {{claim:season.ho.v3_maxmin}}. Every year
of the station's record had been seen before that test was designed, so it is a hypothesis for a
registered confirmation on the full record and not a result; the delivered field keeps the
sensor-sharpened season. The timing evidence is therefore strongest for the phase of the seasonal
cycle and the daily cycle, weak for the seasonal amplitude, and weakest for individual days.

Built from the anchor's quantiles alone, the interval around the field was too narrow: at the
regulatory station it contained {{claim:ceaiv0.held.coverage}} per cent of held-out hours, with
misses on both sides. With the daily cycle refitted to the station and the interval widened by a
factor fitted on the station's earlier hours, it contains {{claim:ceaiv.held.coverage}} per cent of the held-out hours and
{{claim:ceaiv.held.daily.coverage}} per cent of held-out daily means, and {{claim:kandy.cov90}} per
cent of the two sensors' hours, with those misses still leaning to one side
({{ref:s-interval-calibration}}). Across the ladder's cities, where no such widening was applied,
the interval under-covers. One qualification applies to the amplitude of the daily cycle rather than its
timing. The sensor record to which the temporal anchor is sharpened was converted with a constant
relative humidity, and repeating the conversion with hourly humidity reduces the ratio of the morning peak to the midday level in that record from {{claim:v2.rh.constant_rh80.peak_to_trough}} to
{{claim:v2.rh.barkjohn_hourly_rh.peak_to_trough}}. Rebuilt from the training step with that conversion and scored against the regulatory station, the
anchor's daily agreement worsens (correlation {{claim:rhx.hourly.daily_r}} against
{{claim:rhx.const.daily_r}}, with a paired daily error that is larger and whose interval excludes
zero) and the local fraction rises to {{claim:rhx.hourly.f}}, so the constant conversion is kept
({{ref:s-rh-scenario}}). The regulatory station's hourly record
({{ref:s-cea-reference}}) supports the timing and the depth of the morning peak but places the
daily minimum in the deep night, lower than either conversion gives, so the delivered cycle was
refitted to the station; on its held-out hours the delivered night runs
{{claim:cea.hourlyho.production.night_over_midday}} of midday against the station's
{{claim:cea.hourlyho.station.night_over_midday}}. Which part of the sensors' high nights is the humidity conversion and which the low-cost sensors' siting cannot
be separated without co-locating them with the reference.

**Anchored to one station: the level.** Taken from the satellite surface, the field read
{{claim:cea.sat.all.bias_pct}} per cent above the one regulatory record at Kandy, a station in the city
centre ({{ref:s-cea-reference}}); a calibrated low-cost record also sat below it, and only the national
research organisation's record, of undocumented instrument, sat above it. The delivered field is
re-anchored to the station with a factor fitted on its first two and a half years. The station
locates the step at which the excess enters: the corrected Akurana record follows the station
closely and sits {{claim:ceaatt.pct.akurana}} per cent from it on the days both reported, whereas the
anchor at the satellite level sits {{claim:ceaatt.pct.T_basin}} per cent above it. The low-cost
calibration agrees with the regulatory instrument and the satellite level does not, so the
correction was made at that step and nowhere else. On the station's later record, not used for the
fit, the re-anchored field is within {{claim:ceasplit.bias_re}} per cent of the station where the
satellite level was {{claim:ceasplit.bias_sat}} per cent out. That check has three limits: it covers
only {{claim:ceasplit.months}} months; single years are wrong by up to a fifth in either direction;
and it begins at the station's restart, after which the station reads about a third higher
relative to the newer satellite release than before, for reasons the Authority has been asked about
({{ref:s-cea-split}}). The correction does not hold beyond 2023. One station also cannot separate a
level bias from a siting effect. What can be said is bounded: across the interval of the level factor the annual basin means lie
between {{claim:ceabeta.level_lo}} and {{claim:ceabeta.level_hi}} micrograms per cubic metre, at least
{{claim:ceabeta.who_lo}} times the guideline ({{ref:s-kandy-field-level}}). The
consequence runs through every number in {{ref:s-kandy-field}}: the cycles and the partition are
statements about shape and proportion that survive a shift in level, while the annual means, the
exposure figures and the comparison with the guideline do not. For that reason, among others,
no attributable burden is reported ({{ref:app-attributable-burden-projection}}).

**Not supported: the neighbourhood pattern.** The spatial pattern is a construction and should be
read as one. In the model's own sub-kilometre construction the spread inside a typical cell is
{{claim:s2.within_pixel_p90p10}} at midday against {{claim:s2.between_pixel_p90p10}} between cells
({{ref:s-reason-change-support}}), and the measured evidence for variation below the cell, the
roadside pair 300 metres apart, points the same way: most of the variation a resident would
experience lies below the resolution of the field. The step built to place the local increment through terrain-steered
flow lowers the ranking of neighbourhoods from the {{claim:r2.rho_emission_surface}} of the raw
emission surface to {{claim:r2.rho_with_atransport}}, and no model family built on freely
available covariates beat a single land-cover layer by more than the detection limit of
{{claim:phase1.min_detectable}} in rank correlation. Adding a few stations does not change this.
On the full records of the monitored cities, interpolation from three to eight stations clearly
overtook the free land-cover layer in only {{claim:v2.curve.full.holm_crossing}} of twenty-three
cities once multiple testing was accounted for, and neither interpolation nor a satellite PM2.5
surface, which reached a within-city rank correlation of {{claim:v2.curve.full.ghap.median}},
ranked neighbourhoods usefully ({{ref:s-spatial-results-support}}). The population-weighted
exposure of {{ref:s-exposure-weighting}} depends on where the pattern puts the concentration
relative to where people live, and inherits that limitation.

**The partition sits between the two.** The decomposition assigns {{claim:partition.f}} of the
concentration to the local increment. That value is set by a non-negativity constraint on the
increment, which caps how large the background can be, and it is therefore a bound rather than an
identification: it moves from {{claim:partition.f_lo}} to {{claim:partition.f_hi}} across the
anchored years, from {{claim:v2.f.cap_min}} to {{claim:v2.f.cap_max}} across the choice of day
boundary and of the statistic used for the daily minimum, and reaches
{{claim:field.f_form_roll48}} under a 48-hour background window
({{ref:s-partition-constraint-rather-than}}). Under every one of these choices the local fraction
is close to half. Two measurement-based diagnostics at the regulatory station test it without forming an identified
interval: the urban excess over the cleanest regional town gives {{claim:lfs.e1min.f}}, a lower bound because every
regional sensor is in a town, and a combustion-tracer intercept gives {{claim:lfs.e2.co_p5.f}}, an estimate with
biases in both directions ({{ref:s-local-fraction-measured}}). The model, at {{claim:lfs.model.e2_cell}} for that
cell, is broadly consistent with the second; the rule fixed before the comparison classes it as
high against the first route, whose bias runs in the direction that would explain the gap. That is not comparable with source-apportionment shares,
which classify mass by emitting source and not by spatial structure, and it does not establish
how much of the increment is emitted locally rather than formed in the air, which is the question a composition measurement would answer
({{ref:s-future-background}}).

**What Kandy should measure next.** Each limit above points to the same need, local observation,
and the cross-city measurement of {{ref:a-app-panel}} says what form it should take. A station's
value to a daily city-mean estimate lies in its reading entering the estimate each day. Read daily,
one station reduces daily error by {{claim:v2.review.k.day1.median}} per cent, two by
{{claim:v2.review.k.day2.median}} per cent and five by {{claim:v2.review.k.day5.median}} per cent;
used only to calibrate the sensorless estimate, the same stations reduce it by about
{{claim:v2.review.k.cal2.median}} per cent whatever their number. The kind of station matters
little: two stations read on the day are worth about the same whether they are the first local
stations or two of the outer stations from which the background series is built. The difference
between them is {{claim:v2.review.registered_loco.reco.BG2mL2s_rmse.median}} points (95 per
cent interval {{claim:v2.review.registered_loco.reco.BG2mL2s_rmse.lo}} to
{{claim:v2.review.registered_loco.reco.BG2mL2s_rmse.hi}}), and a background series read on the
day differs from the first two stations read on the day by
{{claim:v2.review.registered_loco.reco.BGallmL2s_rmse.median}} points
({{claim:v2.review.registered_loco.reco.BGallmL2s_rmse.lo}} to
{{claim:v2.review.registered_loco.reco.BGallmL2s_rmse.hi}}). Beyond the first few stations the
returns are small for a city mean, and a neighbourhood map is not within reach of a handful of
stations at all. For Kandy this means continuously reporting stations whose readings enter the
estimate daily. The national environmental authority's hourly record from 2019 is the nearest
such source, and could enter the reconstruction day by day for the years it covers rather than
serve once as a calibration; a regional background series from the National Building Research
Organisation network is complementary to it, not ranked against it. A reference-grade instrument among the
stations would add what no low-cost sensor can, by settling the level that the independent
records leave open. The panel on which these values were measured is mostly temperate and mostly
regulatory, whereas Kandy is tropical and monitored by one regulatory station and two low-cost sensors; nothing in the panel suggests that the value
of a daily reading depends on climate, but the panel has too few tropical cities to test it.

**How far the comparison of station types can be trusted.** The registered comparison of rungs on
the information ladder did not compare like with like. The first local stations
entered only as a recalibration of the sensorless estimate, an intercept and a slope fitted once,
whereas the background series entered with its reading on each day. As constructed, the
registered test found the background ahead of the first two stations by
{{claim:v2.conf.reco.bgm2_rmse.median}} points (95 per cent interval
{{claim:v2.conf.reco.bgm2_rmse.lo}} to {{claim:v2.conf.reco.bgm2_rmse.hi}}), and that verdict
stands as a statement about the rungs as built. Once both were used the same way, the difference
was close to zero. The registration had fixed how the test was run, and the test was run exactly
as written behind a parity gate; registration does not check whether a comparison compares like
with like, and a design that treats its arms differently should be expected to find an ordering.
For Kandy the consequence is that the recommendation above does not rank kinds of station; it
rests on how a station's readings are used. An apparent advantage of local stations in the deep
tropics did not survive averaging over station splits either. The like-for-like comparison is a post
hoc re-analysis of the registered data, so the near-equivalence of station types it reports awaits
a fresh pre-specified test.

Read together, the field is an account of when Kandy's air is worse, through the day, the week and
the year, on a level anchored to one regulatory station, with a seasonal swing that is too large and
a spatial pattern that is imposed, not measured. That is less than a validated map, and the map should not be read
as one: its differences between cells are a hypothesis to be tested, not a ranking of
neighbourhoods. It is also more than Kandy has
had, and each of its limits points to a specific measurement, set out in {{ref:ch-measure-next}}
and carried into the further work of {{ref:a-conclusions}}.
