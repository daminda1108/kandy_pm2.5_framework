## Conclusions {#a-conclusions-list}

The conclusions are given against the objectives of {{ref:a-aims}}. This study delivers an hourly
basin-mean reconstruction of PM2.5 for Kandy, an evaluation of it against the city's regulatory
station, and an account of how far each part of it can be trusted. It does not deliver a validated
kilometre-scale map. {{tbl:T4_ledger}} states, for each part of the reconstruction, what the
evidence supports and what it may be used for.

{{tbl:T4_ledger}}

1. **A decomposition that conserves the city-wide mean can be built for Kandy from data available
   everywhere.** The field separates a uniform regional background from a local increment whose
   spatial average is fixed by construction, so an error in the pattern moves material without
   creating it; in the delivered field the city mean departs from the anchor by at most
   {{claim:gauge.drift_hi_pct}} per cent. Each component declares which observations it may use,
   and removing an observation stream reproduces the simpler tier exactly, which is what allows the
   value of each stream to be measured.

2. **Kandy's annual basin-mean PM2.5 exceeds the World Health Organization guideline in every year
   from 2019 to 2023**, at {{claim:kandy.mean_min}} to {{claim:kandy.mean_max}} micrograms per cubic
   metre. The exceedance does not depend on the level correction: across the interval of the level
   factor the annual means lie between {{claim:ceabeta.level_lo}} and {{claim:ceabeta.level_hi}}, at
   least {{claim:ceabeta.who_lo}} times the guideline. Concentrations are highest in the
   north-east monsoon (December to February) and lowest in the south-west monsoon; within the day they peak in the morning and
   evening rush and are lowest in the deep night; and rest-day mornings are cleaner than working-day
   mornings. Weighting by where people live and work raises exposure a few per cent above the area
   mean, an estimate that inherits the uncertainty of the unvalidated pattern. No attributable
   burden is reported ({{ref:app-attributable-burden-projection}}).

3. **Against the regulatory station's held-out record, the reconstruction is right on average,
   right in its timing and wrong in its seasonal amplitude.**
   - *Level.* Fitted to the station over 2019 to mid-2021, the level differs from the station by
     {{claim:ceasplit.bias_re}} per cent over the held-out days, but by {{claim:cea.del.2022.bias_pct}}
     and +{{claim:cea.del.2023.bias_pct}} per cent in the two held-out years, and the held-out window
     begins at the station's restart, after which the station reads about a third higher relative
     to the newer satellite release. The level is a provisional correction anchored to one station,
     not supported after 2023.
   - *Days.* The field follows the station about as well as a scaled reanalysis and better within the
     month, but by squared daily error it beats neither the reanalysis nor the station's own
     climatology, so no day-to-day skill beyond the season is established.
   - *Season.* Most of the held-out error is the seasonal swing, which in the field is fixed by the
     low-cost sensors and is about twice the station's. A season carried by the background, varying
     with each year's regional composition, removes most of it in an exploratory test; it awaits a
     registered confirmation.
   - *Daily and weekly cycles.* Fitted to the station's earlier record, both hold on the held-out
     record: the night is the daily minimum, the morning peak is slightly shallower than the
     station's, and rest-day mornings are cleaner than working-day mornings by about as much as at
     the station.
   - *Interval.* The widened interval contains {{claim:ceaiv.held.coverage}} per cent of held-out
     hours, near nominal on ordinary hours and too narrow in the south-west monsoon and on
     pollution episodes.

4. **The other evidence sets bounds and does not change that picture.** The other records at Kandy
   disagree with one another about the level by more than either disagrees with the field. In ten
   monitored valley and basin cities the construction reproduces the seasonal and daily cycles about
   as well as the anchor stations' own climatology, and on the ladder the deployed temporal model
   improves the daily estimate where its anchor stations reported and by no resolvable amount where
   they did not.

5. **The field is not supported below the kilometre scale, and its spatial pattern is a hypothesis,
   not a measurement.** More of the variation within a city lies inside a single cell than between
   cells, no model built from freely available covariates recovers it, and a handful of interpolated
   stations does not either. At the regulatory station the assumed pattern adds nothing detectable.
   The map may illustrate the construction and guide where to measure. It must not be used to rank
   neighbourhoods or to place interventions.

6. **The local increment is about half of the concentration, consistent with what the station
   measures.** The decomposition's local fraction lies within the {{claim:lfs.e1min.f}} to
   {{claim:lfs.e2.co_p5.f}} measured at the regulatory station, towards its upper end. It is a property
   of the decomposition, set by a constraint, and not a source apportionment: it does not say that
   half of Kandy's PM2.5 is emitted in Kandy.

7. **The measurement worth most to Kandy is a set of continuously reporting stations whose
   readings enter the estimate each day.** On a mostly temperate panel, a station read daily is worth
   several times what the same station is worth as a one-off calibration, the gain flattens after a
   few stations, and the kind of station makes no resolvable difference, a result from a post hoc
   re-analysis that needs a registered confirmation. A handful of stations fixes the level and the
   daily sequence of a city mean but cannot provide a neighbourhood map. For Kandy this means the regulatory
   station's full record entering the estimate daily once a later test record exists, and a
   reference-grade instrument co-located with low-cost sensors to settle the level and the seasonal
   amplitude.

8. **The next step is to test the reconstruction, not to enlarge it.** The work that follows treats
   the delivered field as a locked hypothesis and collects observations able to refute it
   ({{ref:a-future}}).
