# Webapp rebuild "A / The Valley" — build record (2026-10-29)

User decision (2026-10-29): replace the v2 explorer ("the valley breathes", `9fda3e1`–`df8c31f`, kept as webapp tag
`v2-valley-breathes`) with the approved phase-0 direction A (mock-ups `kandy_webapp/design/mockups/`).

## What was built (webapp repo)
- `index.html`, `css/site.css`: full-bleed 3-D valley; this-hour card (valley average, city centre, 90 % range on the
  WHO-anchored scale, one plain sentence, background vs local split bar, mixing and episode badges); drawer with Air
  mass · Where · Weather · Data; time bar (play, day ribbon from the year's scalars, all-days ribbon from `daily.json`,
  date, episodes, Latest & forecast); "How it works" dialog; phone layout below 760 px; 2-D fallback without WebGL.
- `js/valley.js`: the mock-up renderer on the vendored three.js 0.160, with orbit, click-to-pick and a pin. Haze colour
  and opacity from the model value only (no elevation pooling).
- `js/where.js`: plausible-map envelope (k ∈ {0, .15, .30, .45} × {satellite surface, terrain only}, flat member
  excluded from agreement and stated in words), each map with this hour's valley mean via the same split + eps-floor as
  the delivered field; verdicts only where every map agrees; town-to-town answer = a size from F.158, never a direction
  (F.159 coin flip, F.160 activity layers no help).
- `js/store.js` (engine untouched in reconstruction): `init({extras:false})` skips layers the A design does not draw;
  wind library lazy; forecast init reads only the last year to find the end of the record.
- Removed v2-only modules (scene, daystrip, timeline, zones, field, mapview, overlay, wind, showcase).

## Framework side
- `scripts/webapp_a_static.py` → `data/static/daily.json` (per local day: mean, max, tier; days spanning two yearly
  files pooled) and `data/static/pattern_parts.json` (S_emit, confinement c, H_ridge, k set).
- Check: the (satellite, k 0.15) member rebuilt from `pattern_parts.json` and the hour's BLH matches the shipped P to
  max |ΔP| ≤ 1e-4 in 2019 and 2022 (Jan, Jul); 2024–26 ship the 2019–23 climatological pattern instead (median
  |ΔP| 0.02–0.08), which the Where tab states.

## Verification
- Exporter QA gate after the change: reconstruction 0.0010 µg/m³, wind parity 0.0005 → PASS.
- First load: 9 data requests, ≈ 3 MB (was 43 requests / 13.4 MB).
- Headless Edge screenshots `kandy_webapp/design/A/` (desktop morning, Where night with pin, Where midday, phone).
- Interactions checked in the browser pane: tabs, arrow keys, next day, episode menu, town pair, latest/forecast,
  3-D pick → Where + pin + link `#t=…&tab=where&p=lat,lon`, 2-D fallback when WebGL is unavailable.

## Not done / open
- Not pushed (user decision). Release repo untouched (no model change).
- Frame rate not measured on a phone; no live-site check until deployed.
