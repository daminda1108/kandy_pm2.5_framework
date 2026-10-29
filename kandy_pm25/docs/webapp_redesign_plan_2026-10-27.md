# Kandy PM2.5 Explorer — redesign plan (2026-10-27)

Goal: a site that looks made by a good human design team, not a generated dashboard, **without losing anything
that makes it correct**. Status: plan for discussion; nothing built. Decision needed: pick one direction (§4).

## 1. What we keep (non-negotiable)

| keep | why |
|---|---|
| Exact client-side reconstruction (`js/store.js`, payload format, QA gate ≤ 0.25 µg/m³, today 0.001) | the site *is* the model; any redesign that touches numbers re-runs the gate |
| Honesty layer: tiers (anchored / extension / forecast), "indicative" map, 90 % interval shown, burden withdrawn | the project's credibility; it is what reviewers praised |
| Hour-by-hour scrubbing 2019–2026, documented episodes, point query, CSV/PNG downloads, shareable URL (`#t=`) | the useful tools |
| Live forecast tier (GitHub Action, hourly), Medellín proving-ground link | working infrastructure |
| Static hosting (GitHub Pages), no server, no account | free, durable |
| Method page content (already rewritten to the current model) | correct; only its presentation changes |

## 2. What is wrong now (from the live site, 1440×900)

1. **It reads as an admin dashboard.** Dark slate panels, pill buttons, dropdowns for year/month/day/hour, eight
   boxes competing (map, temporal chart, months, weather, background/local, point query, exposure, timeline). No
   hierarchy: nothing says "look here first".
2. **The map is small and boxed** (≈ 45 % of the width, square, left column) — the one thing people came for.
3. **The field looks flat.** On most hours the adaptive colour scale paints the basin a near-uniform yellow
   wash over a busy road/contour basemap; the valley, the most beautiful and explanatory thing about Kandy, is
   invisible.
4. **Time is controlled through forms** (four dropdowns + three buttons) instead of being something you scrub.
   The 2019–2026 strip that does this well is at the very bottom, below the fold.
5. **Typography is default-ish.** One sans throughout, tiny captions, long grey paragraphs; the serif logo is the
   only typographic idea.
6. **Story and explorer are separate tabs** that do not talk to each other; the story is text over nothing.
7. **Uncertainty is numbers in brackets** ("55.7 [18.2–91.8]") rather than something seen.

## 3. What the best human-made examples do (research)

| site | what it does well | lesson for us |
|---|---|---|
| **earth.nullschool.net** (Beccario) | the map *is* the page; dark, full-bleed; animated flow; all controls hidden behind one menu; click for a readout | full-bleed field, quiet chrome, motion carries meaning |
| **Windy.com** | map fills the screen; one **timeline scrubber with play** along the bottom; layer rail on the right; legend bottom-right; location card top-left | the standard grammar for time-on-a-map; copy it, don't reinvent it |
| **Ventusky** | palettes chosen for how weather *feels*; flow lines borrowed from fluid dynamics | colour is meaning, not decoration |
| **ProPublica, "Most Detailed Map of Cancer-Causing Industrial Air Pollution"** (2021, upd. 2023; Malofiej-winning team) | editorial serif headline over a dark map; one sentence of stakes; then you search your own place | lead with the human question, set in type that signals journalism |
| **AQLI** (EPIC, U. Chicago; built by Constructive, user-tested) | one question as the hero: "How much longer would you live if you breathed clean air?" | one human-scale question beats a feature list |
| **NYT "See How the World's Most Polluted Air Compares With Your City's"** (2019) | particles at human scale, compared with *your* city | make 15 µg/m³ physical and personal |
| **Copernicus Climate Pulse** (C3S, 2024) | at-a-glance numbers first, charts second; download/share built in; designed in Illustrator before code | design first, then build; numbers you can quote |

Sources: links in §8. (Climate Pulse was down on 2026-10-27; NYT is paywalled; observations from secondary
sources and earlier knowledge are marked as such in §8.)

## 4. Three directions — pick one

**A. "The Valley" (recommended).** Full-bleed, oblique 3-D view of the Kandy basin (terrain from the DEM we already
hold), haze rendered as a soft translucent volume that thickens and drains through the day. Editorial serif headings,
warm-dark palette (ink, not slate). One bottom timeline (day ribbon + 2019–2026 season ribbon), play button, the
current reading in a single card. Story = a scroll-driven fly-through over the same 3-D scene (mornings fill the
floor, monsoon washes it out, a haze event arrives from the north-east), then hands you the controls.
*Risk:* 3-D adds weight; mitigated by a 2-D fallback on low-end phones.

**B. "Field notes" (editorial, light).** Paper-white, serif, magazine layout (ProPublica/AQLI). A large flat map with
a precise, quiet basemap; small-multiple maps for "a typical day", "a monsoon day", "a haze day". Best for reading
and printing; least app-like. *Risk:* the explorer feels secondary.

**C. "Instrument" (dark, scientific).** nullschool/Windy grammar: full-screen map, flow-line wind animation, layer
rail, everything else in a slide-over drawer. *Risk:* closest to existing tools; less distinctive; story gets lost.

## 5. Proposed structure (direction A)

1. **Hero (first screen):** the valley at dawn, haze pooling; headline in serif — *"Kandy breathes air that is
   half its own."* (from f ≈ 0.51); one line of honesty under it; a "scroll" cue.
2. **Story (scroll, 6 beats):** the valley → the daily breath (morning peak, midday trough, night drain; fitted to
   the CEA station) → the seasons (and the honest note that our swing is too large) → the haze that is not Kandy's
   (background vs local) → what we cannot know (the map is indicative; one station) → "now explore".
3. **Explorer (same scene, controls appear):** map full-bleed; bottom time bar (play, day ribbon, year ribbon with
   episodes marked); top-left "this hour" card (basin, centre, interval drawn as a small band, WHO line); right
   drawer (tabs: Weather · Background/local · Point · Exposure · Download); tier badge always visible.
4. **Method:** long-form reading page, serif body, side-notes, the claims table restyled as cards with evidence
   chips; same text.

## 6. Design system (A)

- **Type:** a serif for display and long-form (e.g. Fraunces or Source Serif 4), a neutral grotesk for UI and
  numbers (e.g. Inter / IBM Plex Sans with tabular figures). Both free (Google Fonts / self-hosted).
- **Colour:** warm ink background (#14110f-ish), paper text; PM scale perceptually uniform and **anchored to WHO
  values** (5, 15, 25, 35, 50, 75) so a colour always means the same concentration (no per-hour adaptive scale by
  default; adaptive becomes an "emphasise pattern" toggle, clearly labelled).
- **Uncertainty as visual:** the interval as a band on every chart; on the map, an "upper bound" toggle that animates
  the haze thicker rather than swapping palettes.
- **Motion:** time-of-day light on the terrain (dawn/day/dusk/night shading), 300–500 ms eased transitions,
  `prefers-reduced-motion` respected.
- **Accessibility:** WCAG AA contrast, keyboard scrubbing, colour-blind-safe scale (checked), text alternatives for
  every chart.

## 6a. Showing space honestly (decided 2026-10-27, after the mock-up review)

**What the evidence supports** (ledger F.68–F.71, F.124; `docs/valley_pm25_variation_research.md`):

- Kandy's real within-city contrast is huge but **sub-grid**: 110 → 4 µg/m³ PM10 over 300 m in the Botanical
  Gardens (Elangasinghe 2008); traffic explains 82 % of the roadside variance. The contrast collapses as the
  averaging support grows — **85× (3 h kerbside) → 4.0× (8 h, 20 sites) → 2.0× (land-use strata) → 3.0× (24 h, 5 sites)
  → 1.23× (the model, 1 km)**. Wickramasinghe 2011: urban heavy-traffic 167 vs rural low-firewood 83 PM10 (2.0×);
  traffic dominates the urban core by day, firewood dominates rurally.
- The model gets the **coarse ordering** right on that transect (Gannoruwa rural = its minimum, Katugastota near
  its maximum; ρ +0.44, n.s.) but compresses the amplitude. Annual 2019–23: whole basin max/min **1.13**; Kandy
  +3.8 %, Peradeniya +4.0 %, Katugastota +3.4 %, Halloluwa +1.8 %, Hantana ridge −1.5 % vs the basin mean — town
  differences are inside the model's uncertainty, so **towns cannot be ranked**.
- Other valleys (10-city panel): terrain drives the station gradient only in true trapping basins (Baoji, Bazhou,
  Shiyan ≈ +0.6–0.7); not where suburbs are cleaner uphill (Medellín) or regional smoke dominates (Chiang Mai).
  Monitors everywhere sit on the valley floor, so the vertical gradient is unsampled; the one city whose stations
  span real relief (Chandigarh) shows the expected signs. Station-count curves: ρ ≈ 0.1 at 3–8 stations, 3/23
  cities cross the satellite raster after Holm (F.124).

**Design rules that follow:**

1. **Haze is drawn from the model value only.** No elevation pooling or emphasis in the renderer (fixed in
   `design/mockups/valley.js`). The valley reads through lighting and terrain, not through invented pollution.
2. **Three layers, labelled by evidence:** *sources* (measured: OSM roads, VIIRS night lights, bus stands),
   *terrain* (measured: enclosure, drainage paths), *the air* (anchored level + indicative pattern at its true
   strength). The pattern has its own toggle and an "indicative" badge.
3. **"Where in the valley?"** in three zones (floor/centre, mid-slope, ridge) as ranges around the basin value, each
   with an evidence badge; no 256-cell numbers.
4. **Point query** returns the valley value + zone range and "not a street-level reading"; never a precise cell.
5. **Support ladder** as a small explanatory graphic in the story ("why a 1 km map is smooth even though streets are
   not": 85× → 1.23×).
6. **A "what would measure this" note** (KOALA 2019 multi-site archive; paired sensors Kandy/Peradeniya,
   Katugastota/Halloluwa, floor/ridge). When such data exist, the layer badge switches from indicative to measured
   for the places covered — a data change, not a redesign.

## 6b. The "plausible maps" mechanism (mock-up A4, 2026-10-29)

Mock-up `kandy_webapp/design/mockups/spatial.html` (screens `04_spatial_night_1440.png`, `05_spatial_midday_1440.png`);
data `kandy_pm25/scripts/webapp_mockup_assets.py --plausible` → `assets/plausible.json`.

**Idea.** The level and timing are anchored; the within-valley pattern `P = S_emit × M`, `M = 1 + κ·w(BLH)·c`, rests on
two priors. So the page draws **the family of maps the model cannot tell apart** — κ ∈ {0, 0.15, 0.30, 0.45} (the F.142
envelope) × {satellite surface, terrain only} — all with the **same valley mean every hour** (T-lock), and shows only
what they agree on:

- **certainty ladder** (How much ●●● · When ●●● · Where ●○○) on the main card;
- **agreement overlay** on the terrain: amber where every patterned map is > +1 % above the average, green where every
  one is < −1 % below, clear where they disagree; opacity also scales with the size of the departure (none below 3 %,
  full from 13 %), so agreement on a trivial difference is not painted;
- the **haze morphs slowly between the plausible maps** (1.4 s each) with a "map k of 8 · same valley average,
  different where" counter, so instability is visible rather than described;
- a **valley cross-section** (Hantana → Kandy → Katugastota) with the terrain profile and the mixed-layer top: before
  sunrise (BLH 82 m) the air sits in the floor below the ridges; at midday (707 m) it mixes over them;
- **place answers** in plain words with the range across maps: "worse than the average in every map", "likely
  cleaner (no map puts it higher)", "can't tell: the maps disagree", or "about the valley average" (all within ±6 %).

**Numbers (7 Dec 2022).** Trapped hours: departures −39 % … +22 %; 13 % of cells above in every patterned map, 7 %
below, 80 % undecided. Mixed hours: −4 % … +6 %, i.e. effectively uniform. The terrain-only κ = 0 map is perfectly
flat ("no pattern at all"); it is excluded from the agreement count and stated on the page as an honest possibility.

**Limits, stated on the page or to add.** "Every map" means every map *in this envelope*: it does not include a second
satellite surface (GHAP vs VanD fine-scale r 0.13) or street-scale variation (6a). A verdict at one trapped hour is
not an annual ranking (annual town differences are inside the uncertainty, 6a). Before build: add GHAP as a source
variant, compute agreement over all hours of a season so a place card can say how often the verdict holds, and keep
the cross-section's haze colour from the production map only.

## 7. Build plan

| phase | work | gate |
|---|---|---|
| 0 | moodboard + 3 static mock-ups (hero, explorer, phone) for the chosen direction; user picks | user sign-off |
| 1 | design tokens (type, colour, spacing) + PM scale; restyle method page first (lowest risk) | visual review |
| 2 | explorer shell: full-bleed map, bottom time bar, drawer; **engine untouched** | QA gate PASS; parity on 3 episode hours |
| 3 | terrain rendering (MapLibre GL + DEM hillshade/3-D, or a custom WebGL layer); field as a texture over terrain | 60 fps on a mid phone or fall back to 2-D |
| 4 | scroll story wired to the same scene | content check against CONTEXT.md |
| 5 | performance (payload already 22 MB lazy-loaded; keep first paint < 2 s), mobile, accessibility, cross-browser | Lighthouse ≥ 90; manual phone test |
| 6 | swap-in on GitHub Pages behind the same URL; old version archived at `/v2/` | user approval to push |

Tooling to decide in phase 0: plain ES modules (as now) + MapLibre GL JS (BSD, free, no token) with self-hosted
tiles (a small PMTiles extract of the Kandy area on GitHub Pages) — keeps "no account, no server". To verify before
committing: MapLibre terrain performance on low-end Android; PMTiles hosting on Pages.

## 8. Sources

- earth.nullschool.net — visited 2026-10-27 (PM2.5 layer over Sri Lanka).
- Windy.com PM2.5 layer (CAMS) — visited 2026-10-27.
- ProPublica, "The Most Detailed Map of Cancer-Causing Industrial Air Pollution in the U.S." —
  https://projects.propublica.org/toxmap/ (visited); ProPublica Malofiej awards:
  https://www.propublica.org/atpropublica/propublica-wins-six-malofiej-awards
- AQLI — https://aqli.epic.uchicago.edu/ (visited); design by Constructive: https://constructive.co/?p=3399
- NYT 2019 air pollution interactive — secondary: https://datainnovation.org/2019/12/visualizing-the-worst-air-pollution-days-of-2019/
- Copernicus Climate Pulse — https://www.informationisbeautifulawards.com/showcase/7204-climate-pulse ;
  https://climate.copernicus.eu/climate-pulse-c3ss-new-tool-monitor-state-our-climate-glance (site down 2026-10-27)
- Ventusky design rationale — https://community.hiveeyes.org/t/the-beauty-of-weather-information/1974
- Information is Beautiful Awards 2024 — https://informationisbeautifulawards.com/news/680-announcing-the-2024-winners
- Scrollytelling references — https://www.maglr.com/blog/best-scrollytelling-examples ;
  https://www.informationisbeautifulawards.com/showcase/5687-umwelt-in-ostdeutschland
