# Webapp redesign v2 — "the valley breathes" (plan, 2026-10-27)

Supersedes the visual layer of `webapp_redesign_plan_2026-10-27.md` (phases 0–3). The engine (`store.js`,
`field.js` reconstruction, QA gate) and the honest-spatial rules (§6a there) stay. Nothing is pushed until the user
has reviewed it locally.

## 1. What the user asked for, and the feedback behind it

- The 3-D map is hard to read: a coloured terrain does not *look like* polluted air.
- Navigation is hard: seven drawer tabs, a card, a legend, a time bar and a story compete.
- Show **how meteorology moves and traps the pollution in 3-D**, and **how emissions change from day to day**
  (traffic and human activity).
- Drop everything carried over from the earlier dashboard; no default "AI" styling or fonts.

## 2. What world-class examples do (research)

| idea | where it is done well | what we take |
|---|---|---|
| Pollution drawn as **air in a volume**, not paint on the ground | NYT Dixie Fire smoke in 3-D from radar ([FlowingData](https://flowingdata.com/?p=65852)); NASA MISR 3-D plume heights ([UN-SPIDER](https://un-spider.org/news-and-events/news/nasa-releases-interactive-3d-visualization-australian-smoke-plumes)); Esri smoke voxels ([Esri](https://www.esri.com/arcgis-blog/products/arcgis-pro/3d-gis/the-science-of-where-a-voxel-visualization-of-smoke-plume-rise-and-dispersion)) | haze as a translucent particle volume sitting in the valley, with a visible top |
| The **lid** as the one idea a reader needs | Utah DEQ inversion explainer ([DEQ](https://www.deq.utah.gov/air-quality/inversions)); UCAR inversion diagram ([UCAR](https://scied.ucar.edu/image/temperature-inversion)); Idaho DEQ | the top of the haze is the mixing height; when it is low, ridges stand above it |
| Valley **day–night cycle** of trapping and flushing | Kathmandu valley studies (MIT, Panday & Prinn): morning and evening peaks, clean afternoons and nights, night cold pool and downslope flow ([MIT](https://dspace.mit.edu/handle/1721.1/37361)) | the cycle we show is the same shape, and the station confirms it |
| **Moving traffic** that reads instantly | deck.gl TripsLayer ([deck.gl](https://deck.gl/docs/api-reference/geo-layers/trips-layer), [Google example](https://developers.google.com/maps/documentation/javascript/examples/deckgl-tripslayer)) | short light trails along the real road network, density set by the hour |
| **Wind as moving particles** | earth.nullschool, Windy | slow particles carried by the valley wind field |
| Editorial type | Production Type's **Newsreader** (commissioned for news reading); **Schibsted Grotesk** (Bakken & Bæck for the Schibsted media group) ([Production Type](https://www.productiontype.com/news/new_fonts_from_production_type_newsreader), [Fontsource](https://fontsource.org/fonts/schibsted-grotesk/about)) | replaces Fraunces + Inter + Source Serif |

## 3. What our data supports — checked today

| element | data | honest status |
|---|---|---|
| haze **density** | delivered field (basin + pattern), every hour | anchored level, indicative pattern (unchanged) |
| haze **top** | ERA5 boundary-layer height `blh`, hourly in the payload. Median 150 m at 05:00 → 1,050 m at 12:00 → 200 m at 23:00 | reanalysis, ~25 km; **F.144: it does not explain the clean nights** (see §4) |
| **wind** | `u10/v10/wspd` hourly + WindNinja valley-flow library (64×64, 16 directions × day/night) already shipped | indicative, not calibrated in Kandy (`meta.wind_note`) |
| rain | `rain` hourly (IMERG) | shown as rain streaks; wash-out not modelled (F.146) |
| **from outside vs made here** | `B` and `basin` hourly. Background is ~70 % of the air at night, ~30 % at the 07:00 peak | model split, f ≈ 0.51 (estimated) |
| **traffic rhythm** | **measured at the CEA station 2019–23** (new check today, 38 months paired): Sunday morning rush **−21 % [−28, −17]** vs weekdays; whole day −9 % [−23, −5]; evening −11 % | measured. The delivered field has a weaker Sunday effect (rush −9 %); say so |
| traffic is what times the peaks | F.23: the holiday drop is 3.7× larger at rush hours than off-peak | measured |
| traffic is **not** most of the mass | F.66: traffic 7.6 %, biomass burning 14.1 % of PM2.5 mass (Katugastota PMF) | must be said beside any traffic animation |
| roads | `layers.json` roads (553 polylines), OSM | measured geometry |
| activity | VIIRS night lights, markets, bus stands, rail (`sources.json`) | measured locations, not emissions |

## 4. The honesty line (non-negotiable)

1. **The model has no dispersion step** (removed F.128). Nothing on screen may suggest that the map was made by
   simulating plumes. The wind particles and the lid are the *weather of that hour*, drawn beside the pollution;
   the haze density is still only the model value. Label: "Weather of this hour (ERA5) — shown for context; the
   pollution level does not come from simulating it."
2. **Nights.** A low lid plus clean nights looks like a contradiction. It is a real one (F.144): at the floor
   station nights are cleanest although ERA5's layer is shallowest. Show it, with one line: "At night traffic stops
   and cool air drains down the slopes, flushing the valley floor" — labelled as the likely explanation, documented
   in other valleys, not tested in Kandy.
3. **Traffic trails are activity, not pollution.** Their density follows the measured weekday/Sunday rush shape at
   the station; the caption says traffic sets the *timing* of the peaks but is under a tenth of the *mass*.
4. **No new places ranking.** Zones only; no street numbers.

## 5. The design

**One scene, three questions.** Remove the drawer. The page asks, in order:

1. **"What is the air like now?"** — the 3-D valley at the chosen hour: a translucent haze volume filling the
   valley up to the mixing height, coloured by the WHO band of the valley average, ridges standing above it when
   it is shallow; wind particles drifting; traffic trails on the roads; sky tinted by the real hour (dawn, day, dusk,
   night). One sentence beneath, generated from the hour: *"Thursday 07:00 — rush hour under a 150 m lid: 38 µg/m³,
   about 2.5× the WHO daily guideline."*
2. **"Why does it change through the day?"** — a 24-hour strip under the scene with three aligned lanes: PM2.5,
   mixing height, traffic rhythm (weekday or Sunday). Dragging it plays the day in the scene. Toggle
   **Weekday / Sunday** shows the measured difference.
3. **"How much is ours?"** — a single split bar: arrived from outside vs made in the valley this hour.

Everything else (date picker, episodes, point query, data download, uncertainty, method) goes into one
**"More"** sheet with three sections, not seven tabs.

**Landing:** the scroll story becomes the front door — five beats: *a haze morning* → *the lid* → *the day
breathes* (play 24 h) → *Sunday vs Monday* → *what arrives from outside* → "Explore any hour since 2019".

**Look (drops all phase-1/2 styling and `style.css`):**
- Type: **Newsreader** (display + text, optical sizes), **Schibsted Grotesk** (UI, labels, numbers with tabular
  figures). No Fraunces, Inter, Source Serif.
- Colour: the sky does the work — a light, atmospheric palette by day (paper, slate, haze ochre), deep blue at
  night; the haze itself in warm greys-to-ochre-to-rust by WHO band. No dark glass panels, no amber pill chips,
  no rounded-card grid; flat, ruled, newspaper-like labels with hairlines.
- Terrain: low-saturation shaded relief with roads and the river; town names as plain labels.

## 6. Build (engine untouched; QA gate after every phase)

| phase | content |
|---|---|
| A | new tokens + fonts; delete `style.css` and the drawer; new shell (scene, sentence, 24-h strip, split bar, More sheet) |
| B | 3-D: haze volume (instanced particles, density = value, top = BLH ×relief scale), lid surface, sky by hour |
| C | wind particles from the WindNinja library + u10/v10; rain streaks |
| D | traffic trails on OSM roads; weekday/Sunday rhythm from the CEA measurement (exported as a small JSON by a script in `kandy_pm25/scripts/`, numbers recorded in the ledger as F.157) |
| E | landing story rewritten on the new scene; phone layout (scene + sentence + strip only); 2-D fallback |
| F | QA gate, headless screenshots (desktop + phone), performance check (target 60 fps on a mid laptop, particle counts capped) |

Out of scope: any change to the field, its numbers or the method page claims.
