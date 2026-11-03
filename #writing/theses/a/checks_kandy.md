### The records at Kandy and what each can test {#s-checks-kandy-carry-weight}

**The two low-cost sensors cannot validate the model.** They enter it three times: the temporal
anchor is trained on their residual, the width of its conformal interval is set from them, and its
seasonal swing is sharpened to theirs. Agreement with them measures the calibration. The comparison
below is shown for completeness, at a seasonal correlation of {{claim:kandy.cycles_seasonal_r}} and a
diurnal correlation of {{claim:kandy.cycles_diurnal_r}}, and those numbers confirm that the
calibration was applied; they are not evidence that the model works. The satellite surface sets the
annual level and the background, and the global satellite product used as a level cross-check draws
on overlapping inputs, so it is quasi-independent.

{{fig:cycles}}

**Three records carry weight.** Two are independent of the model in both directions: the national
research organisation's station and a calibrated low-cost record from a published study. The third,
the regulatory station in the city centre ({{ref:s-cea-reference}}), is independent only for its
record after June 2021, because its earlier record sets the field's level.

{{tbl:T3_2}}

The published record from the national research organisation gives annual means at a site that is
neither of the two sensors. The model at that cell reads {{claim:nbro.model_pixel_2021}} in the first
year, a difference of {{claim:nbro.diff_pct_2021}} per cent from the observed annual mean, and
{{claim:nbro.model_pixel_2022}} in the second, a difference of {{claim:nbro.diff_pct_2022}} per cent:
the field sits below this record in both years. The global satellite-derived surface of Wei and
colleagues [@Wei2023], read at the same cell, also sits below it. The re-anchored field is further
below this record than the satellite-level field was, because the re-anchoring follows the
regulatory station, which reads lower. The two Kandy records therefore disagree with each other by
more than either disagrees with the model. The national record is a single site and two years, from
an instrument whose type is not documented (the network's present Kandy unit also reports carbon
dioxide and fine-mode counts, which suggests a multi-sensor instrument), and it is a comparison of
levels, not of spatial skill.

The comparison tests more than the anchor. The anchor is calibrated to the two low-cost sensors, so
the basin mean is not independent of Kandy observations, but the spatial pattern is: it is an
emission proxy multiplied by a confinement term, both imposed and neither fitted to anything measured
in the city. What the record tests is therefore the **lift**, how far the field rises from the basin
mean to that cell, which is {{claim:nbro.lift_pct_2021}} per cent in the first year and
{{claim:nbro.lift_pct_2022}} per cent in the second. The station sits
{{claim:nbro.station_offset_km}} kilometres from the centre of its cell. The field before the
dispersion step was removed ({{ref:s-spatial-pattern}}) placed more of the local increment in the city
core, where the station is, and matched these annual means more closely; at this one site the
dispersion step helped, whereas across ten monitored cities it lowered agreement with held-out
stations, and the delivered field follows the larger test.

**The level.** After the re-anchoring to the regulatory station ({{ref:s-cea-level}}), the calibrated
low-cost record of the published study differs from the field by {{claim:attan.diff_pct}} per cent,
and the national record sits above it. Two readings of the remaining disagreement are possible. The
first is a change of support: the field is an area mean, the records are points, and points may sit
below or above the cell they fall in ({{ref:s-comparing-areal-model-point}}). The second is a bias in
the level the field takes from the satellite surface, which in the tropical cities of the panel
overstates the mean of withheld stations by a median of {{claim:lvl.tropical.bias_p50}} per cent and
by {{claim:lvl.tropical.bias_p75}} per cent or more in a quarter of them; across the whole panel the
deployed chain's level also reads high at withheld stations ({{ref:s-kandy-model-rung}}). The
regulatory station's comparison with the corrected low-cost record locates Kandy's excess in the
satellite level, and it was corrected there. One station cannot separate a level bias from a local
siting effect, and its method and siting are undocumented, so the delivered level is as good as that
one station. A co-located reference monitor with documented siting would settle it.
