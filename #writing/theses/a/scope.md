## Scope and structure {#a-scope}

The claims of this study are narrower than the problem it addresses, and are stated explicitly
here. The study period is 2019 to 2023, the years whose level is anchored to the satellite
surface. The software that produces the field also extends it to 2026 with a level taken from
the drivers alone; that extension is checked only against the regulatory station
({{ref:s-cea-extension}}) and none of the thesis's other results rest on it.

**Why the regulatory record is not simply fed in.** Kandy's regulatory station has reported hourly
since 2019, and one could ask why the estimate is not just that record, or the record assimilated
hour by hour. There are three reasons. First, the record is used: its first two and a half years
set the field's level, its daily and weekly cycles and the width of its interval
({{ref:s-temporal-anchor}}). Second, its later record is the only independent test of the field at
Kandy, and assimilating it would leave nothing to test against; it is held out instead
({{ref:s-cea-split}}). Third, the station is one point in the city centre with a fifteen-month gap
and an undocumented method, so it gives the city centre's hours where it reported and says nothing
about the hours it missed or the rest of the basin; the reconstruction supplies those, and the
station measures how well. Feeding a station's readings into a daily estimate day by day is,
however, the most valuable use of a station across the panel of monitored cities
({{ref:s-measurement-priority-ordering}}), and the conclusions recommend it for Kandy once the
record is available under agreement and a test record exists beyond it.

**Why a cross-city study is part of a thesis about Kandy.** Kandy cannot test its own
construction beyond one station, and it cannot say what a further station would be worth. Both
questions can be answered only where dense monitoring exists. The ten monitored valley and basin
cities test whether the construction works where the truth is known, and the global panel of
{{ref:a-app-panel}} measures what each kind of observation adds to a daily city estimate. That measurement is
what the measurement priorities for Kandy rest on, which is why it is reported in full. That a
station read every day helps more than one used once to calibrate is expected; what the panel adds
is how much more (about five times as much at two stations), that the gain flattens after a few
stations, that it hardly depends on the kind of station, and that a neighbourhood map is not within
reach of a handful of stations at all. Those are the quantities a city choosing what to buy needs.

It does not claim a validated neighbourhood-scale map of Kandy. {{ref:ch-model-stops}} shows that such a
map cannot be supported at the resolution used, explains why the limit arises from definition
and would not be removed by more data, and shows that a handful of monitoring stations would not supply one either.
It does not claim that the model represents atmospheric chemistry, because it contains none, and
the share of concentration it assigns to the local increment is a bound set by a constraint, not
a source apportionment. It does not claim that the absolute concentration at Kandy is
independently validated: the level is fitted to the one regulatory record at Kandy for 2019 to
mid-2021 and checked against that station's later record over only {{claim:ceasplit.months}} months,
and the other external records disagree with one another. And it does not claim that the construction has been
validated at Kandy itself. What is validated is a procedure, tested on monitored valley and basin
cities by withholding their own observations and applied to Kandy by analogy; Kandy is by
construction the kind of city that validation set excludes, so the transfer is an argument from
resemblance.

The measurement priorities are bounded in the same way. They rest on a cross-city measurement
whose registered panel is mostly temperate and mostly served by regulatory monitors, whereas Kandy
is tropical and monitored by one regulatory station and two low-cost sensors. They are stated for a daily city-mean estimate, and
they do not rank kinds of station, because one registered comparison of station types did not
compare like with like ({{ref:a-discussion}}).

{{ref:a-methods}} describes the data, the model component by component, and the three lines of
evidence by which a field can be checked where no local ground truth exists. {{ref:a-results}}
presents the reconstructed field, its evaluation against the regulatory station and the other
records at Kandy, its performance in monitored cities, the scale at which its
spatial pattern stops being supported, and what the measurement of information value implies for
what Kandy should measure next. {{ref:a-conclusions}} answers the objectives and sets out the
further work the results call for. The appendices carry the supporting work in full: the
cross-city measurement of information value, the tests of spatial structure, the model-based chemical consistency check on
the decomposition, and the machinery that regenerates every number in this document from its
source.
