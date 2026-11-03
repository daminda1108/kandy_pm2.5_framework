## The data streams and their uses {#s-data-streams-their-uses}

**Satellite aerosol retrieval** supplies a daily signal that correlates with column loading
[@Lyapustin2018; @Levy2013]. It is the only stream that observes the atmosphere over Kandy
directly at useful frequency. Its
weaknesses are that it is absent under cloud, which in a monsoon climate is a substantial
fraction of days, and that it carries no diurnal information whatever, because the satellite
passes at a fixed local time.

A satellite-derived annual concentration surface supplies the level [@vanDonkelaar2021]. It is a
fusion product, trained in part on ground monitors elsewhere, and it is used in the model only as
an annual anchor and as a gentle spatial shape. A second, methodologically different surface
[@Wei2023] is used only as a cross-check on the level, and is only quasi-independent of the
first because the two draw on overlapping inputs; {{ref:s-effect-monitor-trained-covariate}}
shows what goes wrong when it is treated as an independent observation.

Reanalysis meteorology supplies wind, boundary-layer height, temperature and humidity at
hourly resolution [@Hersbach2020]. This is the workhorse of the temporal model and it is the
reason a sensorless tier is possible at all. Its limitation is one of scale: a valley
boundary layer fifteen kilometres across is not resolved by a driver whose grid is twice that.
What the driver supplies is the regional state, and the model's task is to map from that state
to a local response.

A global composition reanalysis supplies a chemical prior [@Keller2021]. It enters as a
feature; it is never a training target, and {{ref:s-independent-chemical-check}} uses its speciation for an independent check.
It is itself a model at roughly twenty-five kilometres, so it can corroborate or contradict but
cannot validate.

Precipitation required a decision that is worth recording. The obvious choice, land-surface
reanalysis precipitation, was tested against a representative gauge and rejected: it delivers
approximately twice the gauge total at this site. A multi-satellite merged precipitation product (IMERG) [@Huffman2020] lands
within a few per cent of the same gauge and is used instead. Where it is absent the field reports nothing;
the rejected product is never used as a fallback.

Static geography supplies terrain, roads, land cover, vegetation, night lights and
population [@Farr2007; @OpenStreetMap; @Zanaga2022; @Didan2021; @Hansen2013; @Pekel2016; @Elvidge2017; @Schiavina2023; @Pesaresi2023]. Individually each is a weak predictor. Collectively they make up most of the predictors of the
sensorless tier on the ladder of {{ref:s-marginal-predictive-value-each}}, and they are free
everywhere on Earth. On the ladder they are computed at random points in each city's urban centre,
not at its monitoring sites, so that a city without monitors can compute them too.
{{ref:s-implications-radius-result}} reports that land cover measured over a coarse buffer is the
strongest single spatial predictor in the set.

The two local sensors are low-cost units, their records obtained through PurpleAir [@PurpleAir],
at different elevations, one at roughly 460 metres
about six kilometres north of the city and one at roughly 738 metres on the southern slope. Both
sit on or near the valley floor, not on the ridge; they are not highland sites.

Both records are corrected for the known over-reading of optical sensors with the Barkjohn
equation [@Barkjohn2021], with its humidity term evaluated at a constant relative humidity of
eighty per cent. Because the humidity at Kandy follows a strong daily cycle, this leaves part of that
cycle in the corrected record; {{ref:s-excluded-processes-known-limits}} sets out what this means for
the model.

**The regulatory station** of the Central Environmental Authority in the city centre reports hourly
PM2.5, other pollutants and meteorology, with a gap from July 2021 to September 2022. Its record to
June 2021 enters the construction and its record from October 2022 to August 2023 is held out as the
test ({{ref:s-temporal-anchor}}). The record used is the one served by the Authority's public
platform; a formal agreement for its academic use was being arranged at the time of writing.

**The regional monitoring network** of low-cost units in towns around Kandy reports from mid-2024. It
supplies the day-to-day timing of the extension years and a check on the background's daily series
({{ref:s-background-check}}).
