Table: The temporal anchor rebuilt with each humidity correction of its training record (exploratory)

| quantity | constant humidity (delivered) | hourly humidity | regulatory station |
|---|---|---|---|
| label: night over midday | {{claim:rhx.const.label_night_midday}} | {{claim:rhx.hourly.label_night_midday}} | — |
| label: highest over lowest month | {{claim:rhx.const.label_swing}} | {{claim:rhx.hourly.label_swing}} | — |
| local fraction (mean of 2019 to 2023) | {{claim:rhx.const.f}} | {{claim:rhx.hourly.f}} | — |
| daily correlation | {{claim:rhx.const.daily_r}} | {{claim:rhx.hourly.daily_r}} | — |
| within-month daily correlation | {{claim:rhx.const.anom_r}} | {{claim:rhx.hourly.anom_r}} | — |
| daily RMSE (micrograms per cubic metre) | {{claim:rhx.const.rmse}} | {{claim:rhx.hourly.rmse}} | — |
| correlation of calendar-month means | {{claim:rhx.const.monthclim_r}} | {{claim:rhx.hourly.monthclim_r}} | — |
| hourly: night over midday | {{claim:rhx.const.night_midday}} | {{claim:rhx.hourly.night_midday}} | {{claim:rhx.station.night_midday}} |
| hourly: morning peak over midday | {{claim:rhx.const.peak_midday}} | {{claim:rhx.hourly.peak_midday}} | {{claim:rhx.station.peak_midday}} |

Each column is the anchor rebuilt from its training step with only the humidity correction changed; the constant-humidity column reproduces the delivered anchor exactly. The two label rows describe the corrected sensor record itself. All other rows are against the regulatory station on its held-out days and hours (October 2022 to August 2023), each anchor level-matched to the station on January 2019 to June 2021 by the same rule. The hour-of-day factors fitted to the station were held at the delivered values, which favours the constant-humidity column on the two hourly rows only. Station values are on the hours the anchors are compared on, after screening out readings outside 0 to 500 micrograms per cubic metre, so they differ slightly from those in the comparison with the station.
