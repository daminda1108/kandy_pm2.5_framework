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
an assumed in-vehicle enhancement of 1.5, and the study cited for it measured in-vehicle
concentrations at between zero and one times the roadway's [@Hudda2013]. With that factor set to one,
the uplift is {{claim:thy.expo.uplift_without}} per cent ({{claim:thy.expo.uplift_with}} per cent
with it), so the effect of where people live and work is about two per cent, and the larger figure
rests on an unsupported assumption. Health statements should use the weighted figure with that
range. The weighting changes where the concentration is counted, not its level, so it inherits the
open level question of {{ref:s-checks-kandy-carry-weight}} unchanged.

Projecting that exposure through a published concentration-response function would give an
attributable mortality figure. No such figure is reported: the age-specific mortality the function
requires was not available, the level the exposure rests on is anchored to a single station, and the uncertainty
could not be propagated ({{ref:app-attributable-burden-projection}}).
