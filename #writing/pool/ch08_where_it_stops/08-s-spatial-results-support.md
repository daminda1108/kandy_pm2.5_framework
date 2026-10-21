## What the spatial results support {#s-spatial-results-support}

The operational statement is narrow and, this thesis argues, honest.

**Can a user rank neighbourhoods against what a monitor would read there?** No. The fine spatial
rank of the delivered construction across the ten analogue cities is
{{claim:scorecard.spatial_rho_median}}, no better than a free built-up layer, and {{ref:s-six-negative-results-their}} gives the
bound on what a learned alternative could add.

Would a handful of local stations change that answer? Not at a resolvable size. The spatial
learning curve of {{ref:s-what-stations-buy-map}} found that at three to eight stations neither
interpolation nor a free product, the built-up raster or a satellite PM2.5 surface, ranked
held-out neighbourhoods usefully, and that interpolation clearly overtook the free layer in only
{{claim:v2.curve.full.holm_crossing}} of twenty-three cities once multiple testing was accounted
for. A small Kandy network would supply the level and its day-to-day variation; it would not, on
this evidence, supply a neighbourhood map.

Can a user be told the range their cell spans? Yes. The within-cell distribution is both
well-posed and the larger of the two quantities, and {{ref:s-reason-change-support}} supplies it.

The second question is the more useful one for exposure assessment, and this thesis is not aware
of a gridded product that currently reports it. The number is retained; what it is said to
measure changes.

The spatial rung of the information budget therefore remains a **declared design assumption**
rather than a validated one. The difference from where this project began is that the assumption
has now been tested twice under registrations that could have overturned it, once for a learned
pattern without stations and once for a growing number of stations, and each test reported what it
was able to see. The second test was then narrowed by a post hoc re-analysis, and the narrowed
reading is the one carried forward.

### Three claims at three strengths {#s-three-claims-three-strengths}

The argument of {{this:ch-model-stops}} is easy to compress into something stronger than the evidence, so the
components are separated here and graded.

**Established.** A physically motivated step made the construction worse. Passing the emission
surface through the dispersion solver took rank from {{claim:r2.rho_emission_surface}} down to
{{claim:r2.rho_with_atransport}}, on two independently selected sets of cities, and the step has been
removed from the delivered field. This was a defect in an implementation, not a statement about
information.

Established. A refinement from 238 to 94 metres (about six times finer in area) does not recover
the paired contrast. Within-cell spread exceeds between-cell spread in the model's own
sub-kilometre construction; that is a property of the model, not a measurement. Sub-kilometre structure cannot be placed from the
covariates available.

Established within its detection limit. At the station counts a city like Kandy could afford,
three to eight, adding stations does not produce a usable neighbourhood ranking in the typical
city, siting them by design rather than at random gains nothing resolvable, and tropical cities
cannot be distinguished from temperate ones. The detection limits are large,
{{claim:v2.curve.full.mde_empirical}} and {{claim:v2.curve.reg.mde_empirical}} in rank
correlation, so this is a bound on large effects and says nothing about moderate ones.

Not established. That the best possible use of the available information could not beat the
benchmark substantially. The registered test bounds what a learned pattern added over the best
single predictor at {{claim:phase1.min_detectable}} in rank correlation, which leaves real room
between the benchmark and any ceiling. **The evidence does not exclude a better construction; it
bounds how much better a learned one was able to be on this frame.**

The composite statement the thesis defends is therefore that the current construction is
demonstrably imperfect, and that the available information appears to give a more flexible
construction limited headroom. Those are different claims resting on different evidence, and
{{ref:s-future-alongside}} acts on the first rather than the second, because the first is the one with a known
remedy.

For Kandy the operational conclusion follows from all three. The field's level and its timing
are what observations improve; its fine spatial pattern is not, at any affordable density. A
handful of continuous stations would give the city's level and its days, and the delivered map
should continue to be read as a basin-scale construction with a within-cell range, not as a
ranking of neighbourhoods.
