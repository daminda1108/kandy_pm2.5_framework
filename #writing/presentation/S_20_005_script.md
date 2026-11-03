# Presentation script: S/20/005

Final research presentation, ENS4998, 4 December 2026. 19 slides (three of them the reference list), about 1,750 words: roughly 13 to 14 minutes at a
steady pace, leaving a margin inside the 15 minutes. Times in brackets are targets. Read it aloud twice and cut
anything you stumble on; say it in your own words.

---

**Slide 1: Title** (0:20)

Good morning. My project reconstructs hourly fine particulate matter, PM2.5, for Kandy from 2019 to 2023, and tests
that reconstruction against the city's regulatory monitor. It was supervised by Dr Ranatunga and Dr Dehideniya.

**Slide 2: Outline** (0:20)

I'll start with why Kandy is a difficult place to know the air, then the aim and the model. Most of the talk is the
test against the regulatory station. I'll finish with what the map can and cannot say, and what Kandy should measure
next.

**Slide 3: Why Kandy?** (1:00)

Kandy is a valley city. The ridges around it rise up to about eight hundred and fifty metres above the valley floor,
and at night polluted air can be trapped in the bowl. About ninety-nine thousand people live inside the municipal
boundary, but around three hundred and eighty-nine thousand commuters come in on a weekday, so most of the people
breathing the city's air during the day do not live there.

Yet the city has one regulatory monitor and two low-cost sensors. There is no hourly picture of the air across the
city, which is what you would need to know when and where people are exposed.

**Slide 4: Aim** (0:45)

So the aim had three parts. First, reconstruct the hourly basin-average PM2.5 from data that are free everywhere:
satellite products, reanalysis weather and composition, and geographic layers. Second, test it honestly against the
regulatory station, on days that were kept out of its construction. Third, use what we learn, here and in other
cities, to say which measurements would improve it most.

**Slide 5: The model** (1:15)

The model splits the concentration into two parts. A regional background, shown in blue, arrives from outside the
basin and is the same everywhere. On top of it sits a local increment, in red, which carries all of the spatial
structure. The pattern spreads that increment across the map but cannot change its total, so the city-wide average
is fixed by what we call the temporal anchor.

The anchor is a gradient-boosted tree model. It uses only free predictors, such as boundary-layer height, wind,
rainfall and the reanalysis particulate estimate, and it is trained on the two low-cost sensors. Its yearly level
comes from a satellite-derived surface.

**Slide 6: Which data does what** (1:00)

This slide is the key to the evaluation. The low-cost sensors train the model and set the size of its seasonal swing.
The satellite gives the annual level. The regulatory station of the Central Environmental Authority is used in two
ways. Its record from 2019 to mid-2021 sets the overall level, the shape of the daily and weekly cycles, and the width
of the uncertainty interval. Then the station did not operate for about fifteen months. Its record from October 2022 to
August 2023, two hundred and fifty days, was never used for fitting, and that is the test.

**Slide 7: The reconstructed field** (1:00)

Here is the result. The annual basin mean is between thirteen point six and sixteen point eight micrograms per cubic
metre. That is above the World Health Organization guideline of five in every year, at least two point four times
over, even at the low end of the level uncertainty. About half of the concentration is the local increment, the bars
in red on the right, which is consistent with the zero point three six to zero point five three measured at the
station. That half is a property of the decomposition, not a statement of how much is emitted inside Kandy.

**Slide 8: Level on held-out days** (1:15)

Now the test. Over the two hundred and fifty held-out days the average level is within one per cent of the station.
But that pooled number hides errors in both directions: about minus twenty-one per cent in the short 2022 window and
plus nine per cent in 2023. So the multi-year level is right, and any single year is uncertain by roughly fifteen to
twenty per cent.

There is one more caution. Relative to the satellite, the station reads about a third higher after its 2022 restart
than before. That might be a change in the instrument or its calibration, so I have asked the Authority what changed.
Until then, the test is against a station that may not be quite the same instrument that calibrated the model.

**Slide 9: Day-to-day agreement** (1:00)

Day to day, the reconstruction in red follows the station in black with a correlation of zero point five four. A
reanalysis product, CAMS, scaled to the station, gets zero point five seven, so they are about equal. Within each
month the reconstruction does better, zero point seven five against zero point five three. But I wrote down the test
rule in advance, squared daily error, and by that rule the reconstruction beats neither the reanalysis nor the
station's own monthly averages. So I do not claim day-to-day skill beyond the season.

**Slide 10: The main error: the seasons** (1:00)

The reason is the seasons. The ratio of the highest to the lowest month is three point four in the reconstruction but
one point eight at the station. The model's seasonal swing is fixed by the two low-cost sensors, which exaggerate it,
while the real swing changes from year to year. In an exploratory test, letting the season come from the regional
background brought the swing down to one point eight three. Because I had already seen these years, that is a
hypothesis to register and confirm, not a result.

**Slide 11: Daily cycle and uncertainty** (1:00)

The daily cycle is much better. Kandy has a sharp morning rush peak, a smaller evening peak and its lowest values in
the deep night. Shaped from the low-cost sensors, shown dashed, the model's nights were far too high. Fitted to the
station's earlier record, the night now runs zero point seven seven of the afternoon level, against zero point six nine
at the station, on held-out hours.

The ninety per cent uncertainty interval contains eighty-seven per cent of held-out hours, but only seventy-two per cent
in the south-west monsoon and seventy-seven per cent when the air is above thirty-five. So it is too narrow on the
polluted hours that matter most.

**Slide 12: The one-kilometre pattern** (1:00)

What about the map? The model works on a one-kilometre grid, but most of the variation in a city lies inside a single
cell, not between cells. At the station, the spatial pattern adds nothing detectable. And in ten monitored cities
of the same kind, the pattern ranks sites no better than a free built-up layer, zero point three nine for both. So the
map is a hypothesis to be tested. It should not be used to rank neighbourhoods.

**Slide 13: What Kandy should measure** (1:00)

Finally, what to measure. Across eighty-six monitored cities, I measured what stations are worth to a daily city
estimate. If two stations are read every day, the daily error falls by fifty-three per cent. If the same two stations
are used only once to calibrate the estimate, it falls by eleven per cent. The gain flattens after a few stations, and
it hardly depends on the kind of station. For Kandy that means stations whose readings enter the estimate every day,
and a reference instrument placed beside low-cost sensors to settle the level and the seasonal swing.

**Slide 14: Conclusions** (0:45)

To conclude: Kandy's PM2.5 exceeds the WHO guideline every year. On held-out days the reconstruction is right on
average and in its timing, and wrong in the size of its seasonal swing. Day to day it matches a scaled reanalysis. The
kilometre-scale map is a hypothesis, not a measurement. And the most valuable measurement is a station read every day.

**Slide 15: Future work** (0:40)

Next steps: obtain the full station record under the data agreement and find out what changed in 2022; register and
run the test of a season carried by the background; collocate low-cost sensors with the reference across two
monsoons; and look for earlier multi-site records before designing a network to test the map.

**Slides 16 to 18: References** (0:10)

These are the works the talk draws on. (Pause for a moment, then move on.)

**Slide 19: Thank you** (0:10)

Thank you. I'm happy to take questions.

---

## Question and answer: where to find the backup slide

Slides 16 to 18 are the reference list. Slide 20 is the index of the supporting material: click a group to jump to it; each section opener lists its slides as links; and "◀ Index" at the top right of any backup slide returns to the index. In slide-show mode you can also type a slide number and press Enter.

| If they ask about... | Short answer | Slide |
|---|---|---|
| earlier measurements in Kandy | every record above the WHO guideline; traffic under 8 % of mass at Katugastota | 22, 23 |
| which datasets you used | all free: GEOS-CF, ERA5, CAMS, MAIAC, TROPOMI, IMERG, satellite PM2.5, SRTM | 24 |
| what each method is based on | Lenschow decomposition, Barkjohn correction, LightGBM, conformal intervals | 25, 27 |
| how good the input products are | GEOS-CF v1.0 aerosol 20 to 50 % high, so scaled; daily 1 km product R² 0.91 | 26 |
| how good the model is on its own | hourly R² 0.33; daily r 0.52 and 0.62 on a withheld sensor | 28 |
| whether the low-cost sensors are right | corrected Akurana within 5 % of CEA, r 0.89; the excess was in the satellite level | 29 |
| why the local fraction is about half | a constraint on the decomposition; 0.45 to 0.52 across choices; measured 0.36 to 0.53 | 30 |
| the terrain and the sensor sites | about 850 m of relief; Akurana ~460 m, Hantana ~738 m | 31 |
| why not just use the CEA station | it is used to mid-2021; its later record is the only test; one point with a gap | 33 |
| how the level was corrected | factor 0.80 (0.70 to 0.92); single years 0.74 to 1.03; WHO exceedance holds | 34 |
| the 2022 restart / is the test fair | station 1.36 times higher relative to the satellite after the restart; asked CEA | 35 |
| whether the model beats simple methods | no by squared error; about equal to scaled CAMS; better within the month | 36 |
| the seasonal error | station swing varies by year, field's is fixed; background season better in 6 of 6 | 37 |
| does the literature agree on the season | 2019: station lowest in December (Senarathna 2024); highest Mar-Apr (Seneviratne 2017) | 38 |
| how the daily cycle was fixed | refitted to the station under a rule set beforehand; shape r 0.71 to 0.98 | 39 |
| weekends and holidays | rest-day mornings 0.87 of a working day; Senarathna also found Sundays lowest | 40, 47 |
| the uncertainty interval | 68.7 % before widening, 87.1 % after; 71.9 % in Jun-Aug, 77.1 % above 35 | 41 |
| pollution episodes | Dec 2022: timing caught, peak under-estimated (46 vs 67) | 42 |
| the humidity correction | hourly-humidity version is worse at CEA, so the constant one is kept | 43 |
| 2024 onwards | r 0.73 but level 38 % low; not used in the thesis | 44 |
| other Kandy records | NBRO daily r 0.40, level −26 to −30 %; records disagree with each other | 46 |
| how your results compare with published work | daily, weekly, seasonal, level and sources side by side | 47 |
| standards | above WHO 5 every year; within the Sri Lanka annual 25 | 48 |
| does the method work elsewhere | ten cities: cycles as good as the stations' own; spatial rank 0.39 = free layer | 49 |
| why not a neighbourhood map | most variation is inside a 1 km cell (1.27 vs 1.05) | 51 |
| the terrain confinement | changes the map, not the station agreement (r 0.54 at every setting) | 52 |
| why dispersion was removed | lowered rank agreement 0.37 to 0.27 across ten cities | 53 |
| health / exposure | +1.6 % to +5.7 % above the area mean; no death toll reported | 54 |
| how many stations Kandy needs | daily-read stations: 42 % at one, 53 % at two, little gain after five | 56 |
| local vs regional stations | used the same way they are worth about the same (post hoc) | 57 |
| weaknesses | the limitations slide lists them | 59 |
| can the numbers be trusted / reproduced | every number regenerated from result files at each build | 60 |
| a reference | the list at the end of the talk | 16 |
