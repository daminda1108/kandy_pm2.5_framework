## The temporal anchor {#s-temporal-anchor}

The temporal anchor *T*(*t*) is the concentration averaged over the basin at each hour. It carries
the level of the field and all of its variation in time, and because the pattern has unit mean it
is also the field's city mean, to within the build tolerance of {{ref:s-decomposition-conserves}}.
It is built in the following steps, in this order.

**A prior from a composition model.** The hourly PM2.5 of the global composition forecast system
GEOS-CF [@Keller2021], averaged over the basin, is scaled to the local sensors by a single ratio
and a per-sensor offset. The scaled prior supplies the large-scale variation that a model trained
on two sensors could not learn alone, including regional episodes.

**A learned correction.** Gradient-boosted regression trees (LightGBM [@Ke2017]) learn the residual
between the two Kandy sensors and the scaled prior. The predictors are exogenous only: reanalysis
meteorology (boundary-layer height, ten-metre wind, temperature, dew point, precipitation, surface
solar radiation, and the temperature at 925 hPa with an indicator of the overnight inversion
[@Hersbach2020]), the reanalysis particulate concentration of the Copernicus service [@Inness2019],
satellite aerosol optical depth and tropospheric nitrogen dioxide with the time since each overpass
[@Lyapustin2018; @Veefkind2012], the tendencies of the composition prior, calendar and solar
geometry, and the identity, position and elevation of the sensor. No measured concentration from an
earlier hour is used. A model with such lags scores better on the hours a sensor observed, but it
cannot predict the hours no sensor observed, and those are most of the record. Three heads are
fitted, for the fifth, fiftieth and ninety-fifth percentiles, on every hourly sensor observation
from 2018 onwards.

**An interval.** The two outer heads are widened by conformal calibration, computed separately for
each month and each six-hour block of the day from predictions made with one month of one sensor
withheld at a time [@Romano2019]. The nominal interval is ninety per cent.

**A level from a satellite surface.** Each year the whole series is shifted by a constant so that
its annual mean equals the annual mean of the van Donkelaar satellite-derived surface over the
basin [@vanDonkelaar2021]. The shift moves the level and leaves the shape and the interval width
unchanged. The target is the **area** mean of the surface. It is deliberately not the reading of a valley-floor
monitor: forcing the basin mean to a valley-floor value over-predicts the ventilated ridge by about a
factor of two, and {{ref:s-comparing-areal-model-point}} explains why a point on the valley floor is
not an estimate of the area mean.

**A level factor from the regulatory station.** The satellite level is then multiplied by a single
factor, fitted as the ratio of the regulatory station's mean to the field's mean at the station's
cell over January 2019 to June 2021 and held fixed for every year. The factor scales the whole
series, so the shape is kept and no hour is pushed below zero, and it scales the background by the
same amount ({{ref:s-regional-background}}), so the local fraction changes only through the
background's fixed marine floor. Why the factor is needed, and its value, are results
({{ref:s-cea-level}}).

**An amplitude correction.** A model of this kind regresses towards the mean: the learned series
reproduces the shape of the observed daily and seasonal cycles while damping their amplitude.
Multiplicative factors for each month map the model's seasonal climatology onto that of the sensor
record, and the annual mean is then restored.

**A daily cycle from the regulatory station.** Factors for each local hour are chosen so that the
field at the station's cell reproduces the station's mean daily cycle over the same fitting window;
each year's mean is restored again. The month factors still come from the sensor record.

**A weekly rhythm from the regulatory station.** The local increment, the part of the field above
the background, is multiplied by one factor for each combination of day type (working day, Saturday,
Sunday or public holiday, including the monthly Poya day) and time band (night, morning, midday,
evening), fitted at the station over the same window. Each time band is renormalised to its
fitting-period mean, so the annual mean is unchanged and only the distribution across the week moves.

**A wider interval.** The spread of the anchor's outer quantiles about its median is multiplied by a
single factor, the smallest that contains ninety per cent of the station's hours in the fitting
window. Because the factor acts on the anchor before the background and the pattern are applied,
every quantile of the field still averages exactly to its widened anchor.

Each of the three steps fitted to the regulatory station was adopted under a rule written before the
station's later record was scored. Which record enters which step, and over which period, is
therefore:

- **the two low-cost sensors, 2018 onwards:** the learned correction, the conformal interval and the
  seasonal amplitude;
- **the satellite surface, each year:** the annual level and the background's level;
- **the regulatory station, January 2019 to June 2021:** the level factor, the daily cycle, the weekly
  rhythm and the interval width;
- **the regulatory station, October 2022 to August 2023:** nothing; it is the test
  ({{ref:s-cea-split}}).

The anchor is therefore **calibrated to the two Kandy sensors**, so agreement with them cannot be
used as validation and {{ref:s-checks-kandy-carry-weight}} does not use it. Its **skill is modest at
the hourly scale**: the figures are given in {{ref:s-excluded-processes-known-limits}}, and most of the
anchor's skill lies in the daily and seasonal variation that {{ref:ch-validation-without-local-ground}}
tests.

Years after the last published satellite surface (2024 to 2026) come from a separate tier driven by
the same predictors and trained on the anchored years, with its day-to-day timing taken from the
island's regional monitoring network. It is labelled as an extension and is not part of the evidence
({{ref:s-cea-extension}}).
