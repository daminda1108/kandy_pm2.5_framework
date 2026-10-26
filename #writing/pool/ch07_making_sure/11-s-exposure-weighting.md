## Exposure weighting {#s-exposure-weighting}

{{ref:ch-kandy-setting-record-stakes}} gave health as one of the two stakes. The step this section takes toward it is a
measurement on this project's own field: where people are relative to where the concentration is.
How a mortality estimate would follow from it, and why none is reported, is set out in {{ref:app-attributable-burden-projection}}.

**The area mean under-states exposure.** People are not distributed uniformly over the basin;
they concentrate in the higher-concentration core [@Tatem2017; @Elvidge2017]. For {{claim:exposure.year}} the unweighted
basin mean is {{claim:exposure.area}} micrograms per cubic metre, the residential-weighted mean
is {{claim:exposure.residential}}, and the population-weighted mean is
{{claim:exposure.dynamic}}. That is an uplift of {{claim:exposure.uplift_pct}} per cent over the
area mean, but most of it does not come from where people are. The commuting term is multiplied by
an assumed in-vehicle enhancement of 1.5. The enhancement depends on how people travel: inside
open vehicles in Delhi and Colombo, PM2.5 was 1.5 to 3.4 times the ambient value, in non-air-conditioned
buses about 2 times, and in closed or air-conditioned cars 0 to 1 times [@Apte2011; @Adikaram2025;
@Hudda2013]. Kandy's commuting mode shares are not known, so the factor is plausible but not measured.
With that factor set to one, the uplift is {{claim:thy.expo.uplift_without}} per cent
({{claim:thy.expo.uplift_with}} per cent with it), so the effect of where people live and work is
about two per cent, and the larger figure rests on the assumed commuting enhancement. Health statements should use the weighted figure with that
range. The weighting changes where the concentration is counted, not its level, so it inherits the
open level question of {{ref:s-checks-kandy-carry-weight}} unchanged.

Projecting that exposure through a published concentration-response function would give an
attributable mortality figure. No such figure is reported: the age-specific mortality the function
requires was not available, the level the exposure rests on is anchored to a single station, and the uncertainty
could not be propagated ({{ref:app-attributable-burden-projection}}).
