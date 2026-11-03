### Sensitivity to the humidity correction {#s-rh-scenario}

The sensor record on which the temporal anchor is trained was corrected for the over-reading of
optical sensors with a constant relative humidity of eighty per cent
({{ref:s-data-streams-their-uses}}). The same correction can be applied with the hourly reanalysis
humidity instead. Which is right cannot be settled without a co-located reference instrument, so the
choice was tested as a controlled experiment: the anchor was rebuilt from its training step twice,
once with each corrected record, with every other input, setting and step held fixed. Both records
come from the same raw sensor signal, recovered by inverting the constant-humidity correction; the
{{claim:rhx.nomet_rows}} recorded hours without meteorology, none of them training hours, keep the
constant-humidity value in both. Each rebuild trains the anchor's three quantile models on the
{{claim:rhx.train_rows}} training hours and re-anchors them to the satellite level. It then sharpens
them to the month and hour climatology of its own record, applies the hour-of-day factors fitted to
the regulatory station ({{ref:s-cea-reference}}) and rebuilds the background with the production
code.
The constant-humidity rebuild reproduces the delivered anchor and background exactly, which checks
that the experiment changes nothing else. Both anchors were scored against the regulatory station on
its held-out days, each level-matched to the station over January 2019 to June 2021 by the same
rule. The decision rule was written down before either was scored. The hourly correction would
replace the constant one only if it reduced the station's daily error with an interval that excludes
zero, and without lowering the correlation of calendar-month means by more than two
hundredths.
The analysis is exploratory.

{{tbl:T3_rh_scenario}}

The hourly correction changes the sensor record in the way expected of it. The record's nights fall
from {{claim:rhx.const.label_night_midday}} to {{claim:rhx.hourly.label_night_midday}} of the midday
level, so night drops below midday, and its seasonal contrast widens from
{{claim:rhx.const.label_swing}} to {{claim:rhx.hourly.label_swing}} between the highest and lowest
months.

Carried through the anchor, it makes the agreement with the regulatory station worse. On the
{{claim:rhx.days}} held-out days the daily correlation falls from {{claim:rhx.const.daily_r}} to
{{claim:rhx.hourly.daily_r}}, and the correlation within the month from {{claim:rhx.const.anom_r}}
to {{claim:rhx.hourly.anom_r}}. The daily error rises from {{claim:rhx.const.rmse}} to
{{claim:rhx.hourly.rmse}} micrograms per cubic metre. Paired day by day, the hourly correction's
squared error is larger by {{claim:rhx.paired.mean}} ({{claim:rhx.paired.lo}} to
{{claim:rhx.paired.hi}}) squared micrograms per cubic metre, with an interval from a bootstrap over
weeks that excludes zero. Only the correlation of calendar-month means improves slightly, from
{{claim:rhx.const.monthclim_r}} to {{claim:rhx.hourly.monthclim_r}}. Under the rule written in advance
the constant-humidity correction is kept.

The choice moves the local fraction from {{claim:rhx.const.f}} to {{claim:rhx.hourly.f}}, by three
to four hundredths in every year. That shift is about half the spread across the cap's
specification ({{claim:v2.f.cap_min2}} to {{claim:v2.f.cap_max2}}) and takes the fraction above the top
of that range, because the coherence cap reads each day's lowest
hour and the hourly correction lowers the nights. On the station's held-out hours the hourly rebuild
gives nights at {{claim:rhx.hourly.night_midday}} of midday and a morning peak
{{claim:rhx.hourly.peak_midday}} times midday. The delivered anchor gives
{{claim:rhx.const.night_midday}} and {{claim:rhx.const.peak_midday}}, and the station
{{claim:rhx.station.night_midday}} and {{claim:rhx.station.peak_midday}} on the same hours. These two ratios are not a fair
comparison of the corrections, because the station-fitted hour factors were held at the delivered
values and so correct the hourly rebuild's cycle a second time; the daily scores barely depend on
those factors, which mostly redistribute each day's total between its hours.

Neither correction is validated against a co-located reference instrument, and the station is not
co-located with the sensors, so the experiment shows which correction the station's record favours
within this construction, not which is physically right. The collocation planned in
{{ref:s-future-collocation}} is designed to decide that. Until it does, the local fraction carries
this choice as an additional sensitivity of about three to four hundredths.
