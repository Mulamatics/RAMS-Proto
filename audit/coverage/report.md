# Task 0.2: Mapillary coverage audit (Gate G0)

Audit date 2026-12-08. Rules `open-v0.1` (file `rules/open-v0.1.yaml`), model: none (no model is used here), release: none (audit only). Every number below comes from `audit/coverage/` code run on that date. Labels: [Certain] = computed here or read from the source, [Likely], [Guessing].

## Summary

- **G0 coverage passes [Certain, with the stated rule choices].** The recommended zones D1 + D2 + D3-Gurugram give **53.5 km** of grade A or B on the main network (motorway to tertiary), against a 40 km minimum, at the plan's 24-month limit.
- **D1 alone gives 34.8 km. D1 + D2 alone gives only 40.6 km**, a 0.6 km margin. D3-Gurugram is what makes the margin comfortable. Noida adds nothing (0.3 km).
- **The 36-month fallback barely helps [Certain]:** it adds 0.6 km in D2, 1.2 km in Noida, 0 in D1 and Gurugram. Imagery is either recent or old (see the histogram), with little in the 24 to 36 month band. If coverage had failed, the 36-month widening would not have rescued it; D3 did that job.
- **D1's recency is one capture campaign [Certain]:** 68% of D1's 45,324 images were taken in February 2026 (313 sequences). Grade A needs the newest image within 12 months, so from about 8 February 2027 most D1 grade A sections become B (still counted), and from about 8 February 2028 they become C. Plan demo dates and any "grade A" claim accordingly.
- **Daylight matters, and the threshold is my guess [Guessing].** The plan says only "daylight". I used sun elevation of at least 10 degrees. About 30% of D1 images were taken between 17:00 and 19:00 IST, much of it after the winter sun drops below that limit. With no daylight test D1 has 56.5 km of A or B instead of 34.8 km (table below). The owner or CRRI should confirm what "daylight" means for model input; the model may cope with dusk frames.

## Method (as run)

1. **Images.** `crawl_mapillary.py` pulls `/images?bbox=` metadata (fields from Appendix A) for each zone box, starting from 0.02 x 0.02 degree cells (0.0004 sq deg, under the 0.01 limit) and splitting any cell that returns 2,000 results into four. 4 workers, 0.15 s pause, exponential backoff on 429/5xx. Result: D1 88 calls (17 splits), D2 28 (2), D3-Gurugram 25 (0), D3-Noida 36 (0); no cell hit the minimum size while still full. Only IDs and metadata are stored (`data/raw/mapillary/*.jsonl`, not committed). Dates are filtered on our side.
2. **Roads.** D1, D2: OSM ways from `data/raw/osm_delhi_highways.json` (task 0.5, timestamp 2026-12-08T10:30Z) clipped to the zone box. D3: fetched from Overpass for the Gurugram and Noida boxes on the same day (`fetch_roads_d3.py`, generic User-Agent). Classes: motorway, trunk, primary, secondary, tertiary and their links ("main network"), plus unclassified and residential ("all drivable"). Service roads, tracks and footways are excluded.
3. **Stations and sections.** 100 m sections, stations every 5 m, one set per direction of travel (two ways for two-way roads, one for `oneway`; roundabouts one way), in EPSG:32643.
4. **Observed station (Appendix B).** An eligible image is 3 to 15 m behind the station, its `computed_compass_angle` is within 30 degrees of the direction of travel, and the station is within 25 degrees of where the camera looks. For 360 degree images the heading is taken as the travel direction (plan Section 5.5 renders views along the road).
5. **Eligible image.** Captured within 24 months (36 for the fallback), `quality_score` of at least 0.5, sun elevation of at least 10 degrees at `captured_at` (NOAA formula, location and time from the image). Empty `quality_score` counts as not eligible; this affects 0% of images in these zones, so it does not matter here.
6. **Grade (Section 8.3).** A: at least 80% observed and newest observing image at most 12 months old. B: at least 50% and at most 24 months. C otherwise. The "good SfM fit" test for A cannot be checked from metadata; every image here has a `computed_geometry`, which I treat as a pass [Likely].
7. **Km.** Road-km: a two-way road's two directions each count half their length, and each direction is graded separately. The "best direction" variant below changes A+B by under 1 km.
8. **Zones (boxes, WGS84).** D1 77.17-77.26 E, 28.57-28.64 N. D2 77.18-77.28 E, 28.50-28.57 N (images fetched to 28.58; roads clipped at 28.57 so no section is counted in both D1 and D2; an earlier run with an overlap double counted about 6 km). D3-Gurugram 77.00-77.10, 28.40-28.50. D3-Noida 77.30-77.42, 28.50-28.62. Only Gurugram and Noida were audited for D3. Faridabad, Ghaziabad, Sonipat and other Haryana or UP corridors were not.

## Km by grade per zone (headline)

Main network, 24-month limit, plan defaults.

| Zone | Grade A km | Grade B km | Grade C km | A + B km | Network km |
|---|---|---|---|---|---|
| D1 central New Delhi | 24.5 | 10.3 | 371.9 | 34.8 | 406.7 |
| D2 south Delhi | 3.0 | 2.8 | 347.4 | 5.8 | 353.2 |
| D3-Gurugram | 0.0 | 12.9 | 464.9 | 12.9 | 477.8 |
| D3-Noida | 0.0 | 0.3 | 785.6 | 0.3 | 785.9 |

Grade C is most of the network: Mapillary coverage follows the main axes and a few campaigns, not every lane of every colony. The full tables, including all drivable roads and the 36-month variant, are under "Detailed tables".

## Coverage map and date histogram

![Coverage map: 100 m sections coloured by 24-month grade](coverage_map.png)

![Image capture dates per month, with 12, 24 and 36 month limits](date_histogram.png)

Monthly counts: `date_histogram.csv`. Reading the histogram [Certain]:
- D1: a single burst in February 2026 (30,952 images), little else since 2023.
- D2: a 2019 burst, then 2024 to 2026 bursts; 39% of images are within 24 months; 33% are 360 degree images.
- D3-Gurugram: bursts in 2016, 2018, 2019, 2021, 2025 and late 2026; only 9% within 12 months, 45% within 24.
- D3-Noida: 62% of images are from January 2026 alone, but only 48% pass `quality_score` 0.5 and 54% pass the daylight test. Almost nothing is gradable.

## G0 checks

| # | Check | Result | Evidence |
|---|---|---|---|
| 1 | At least 40 km of grade A or B across the chosen zones (D1, D2, D3-Gurugram) | **Pass** | 53.5 km main network at 24 months (34.8 + 5.8 + 12.9). All drivable: 58.7 km. Weakest case: D1 + D2 only is 40.6 km. |
| 1b | Same, if only D1 + D2 are chosen | Pass, marginally | 40.6 km (main), 45.6 km (all drivable). Would likely fall below 40 km with a stricter daylight limit [Likely]. |
| 2 | At least one chosen zone expected to have worse roads than central New Delhi, with the reason | **Pass [Likely]** | D2 and D3-Gurugram, reasons below. This is an expectation, not a measurement; nothing in Mapillary metadata measures condition. |

Reasons for check 2 [Likely unless marked]:
- D1 is the Lutyens' area: NDMC and CPWD roads, which the plan expects to be well kept (plan Section 4.3).
- D2 is mostly MCD and PWD roads with older, narrower carriageways and utility cuts; 81% of its road length is residential or unclassified, against 71% in D1 (measured from OSM, [Certain]).
- D3-Gurugram: monsoon pothole damage on Gurugram corridors is widely reported in the press [Guessing, not checked here]; its roads are GMDA, HSVP and NHAI maintained, outside Delhi.
- OSM `surface` tags do not separate the zones [Certain]: 93 to 98% of tagged km is asphalt or concrete everywhere, with 1% to 4% unpaved, and `smoothness` is tagged on 0.3% to 2.9% of km. Do not cite OSM as evidence of worse roads.
- The real test of "worse roads" is whether the model finds more damage in D2 and D3 than in D1 in task 1.x validation. Check 2 should be read as "a plausible contrast we can afford to show", not a finding.

## Recommended zone choice (for `rams-writer`)

1. **D1, central New Delhi, as the Delhi showcase.** 34.8 km A or B on the main network; best Mapillary coverage; recent. Corridors: Janpath, Mother Teresa Crescent, Akbar Road, Ashoka Road, Prithviraj Road, Man Singh Road, Kartavya Path radials. Risk: nearly all of it is one February 2026 campaign, so grade A ages to B in February 2027.
2. **D2, south Delhi, as the "mixed condition" zone.** Only 5.8 km of A or B on the main network (6.8 km all drivable); scattered. It is worth keeping because it is in Delhi and the roads are plausibly worse, but it cannot carry the gate. Candidate corridors: Feroze Gandhi Road, Shiv Mandir Marg, Veer Savarkar Marg, Shaheed Jeet Singh Marg, Mahatma Gandhi Marg (Lajpat Nagar side).
3. **D3 = Gurugram, not Noida.** 12.9 km of grade B, no grade A (only 9% of images within 12 months). Best corridors: Delhi-Gurugram Expressway (3.4 km of 25.9) and Golf Course Extension Road (2.2 km of 14.3). Noida has 0.3 km and low image quality.
4. **Fallbacks.** The 36-month widening is not worth using (adds about 1.8 km across all zones). Per the owner's decision there is no Track H. If 53.5 km looks too thin for a 40 to 80 km demo, the cheapest lever is to review the daylight rule (D1 alone would go to 56 km), then to add another D3 corridor, which was not audited.
5. **Caveat on the headline.** Grade A or B means "enough recent daylight frames", not "analysable at the quality the model needs". Frame quality, blur and ground projection are tested in later tasks.

## Sensitivity (main network, A + B km)

| Zone | variant | A | B | A+B km |
|---|---|---|---|---|
| D1 | plan defaults (24 mo, sun>=10, heading 30, view 25) | 24.5 | 10.3 | 34.8 |
| D1 | best direction per section (not per direction) | 25.4 | 10.2 | 35.6 |
| D1 | no daylight test | 39.9 | 16.5 | 56.5 |
| D1 | sun>=0 (any daylight) | 32.7 | 13.0 | 45.7 |
| D1 | no daylight test + 36 months | 40.0 | 16.4 | 56.5 |
| D2 | plan defaults (24 mo, sun>=10, heading 30, view 25) | 3.0 | 2.8 | 5.8 |
| D2 | best direction per section (not per direction) | 3.0 | 2.8 | 5.8 |
| D2 | no daylight test | 3.0 | 2.8 | 5.8 |
| D2 | sun>=0 (any daylight) | 3.0 | 2.8 | 5.8 |
| D2 | no daylight test + 36 months | 3.0 | 2.9 | 5.9 |
| D3-Gurugram | plan defaults (24 mo, sun>=10, heading 30, view 25) | 0.0 | 12.9 | 12.9 |
| D3-Gurugram | best direction per section (not per direction) | 0.0 | 13.1 | 13.1 |
| D3-Gurugram | no daylight test | 0.0 | 12.9 | 12.9 |
| D3-Gurugram | sun>=0 (any daylight) | 0.0 | 12.9 | 12.9 |
| D3-Gurugram | no daylight test + 36 months | 0.0 | 12.9 | 12.9 |
| D3-Noida | plan defaults (24 mo, sun>=10, heading 30, view 25) | 0.0 | 0.3 | 0.3 |
| D3-Noida | best direction per section (not per direction) | 0.0 | 0.3 | 0.3 |
| D3-Noida | no daylight test | 0.0 | 0.3 | 0.3 |
| D3-Noida | sun>=0 (any daylight) | 0.0 | 0.3 | 0.3 |
| D3-Noida | no daylight test + 36 months | 0.0 | 0.3 | 0.3 |

Rows: plan defaults; best direction per section; no daylight test; sun elevation of at least 0 degrees; no daylight test with 36 months.

## Detailed tables

### km by grade, 24-month limit (plan default), main network (motorway to tertiary and links)

| Zone | A | B | C | A+B | total |
|---|---|---|---|---|---|
| D1 | 24.5 | 10.3 | 371.9 | 34.8 | 406.7 |
| D2 | 3.0 | 2.8 | 347.4 | 5.8 | 353.2 |
| D3-Gurugram | 0 | 12.9 | 464.9 | 12.9 | 477.8 |
| D3-Noida | 0 | 0.3 | 785.6 | 0.3 | 785.9 |

### km by grade, 24-month limit (plan default), all drivable (adds unclassified, residential)

| Zone | A | B | C | A+B | total |
|---|---|---|---|---|---|
| D1 | 27.4 | 11.4 | 917.0 | 38.8 | 955.8 |
| D2 | 3.3 | 3.5 | 1263.1 | 6.8 | 1269.9 |
| D3-Gurugram | 0.0 | 13.1 | 2066.6 | 13.1 | 2079.7 |
| D3-Noida | 0 | 0.3 | 2594.0 | 0.3 | 2594.3 |

### km by grade, 36-month limit (fallback, B sections would be labelled 'older imagery'), main network (motorway to tertiary and links)

| Zone | A | B | C | A+B | total |
|---|---|---|---|---|---|
| D1 | 24.5 | 10.3 | 371.9 | 34.8 | 406.7 |
| D2 | 3.0 | 3.4 | 346.7 | 6.4 | 353.1 |
| D3-Gurugram | 0 | 12.9 | 464.9 | 12.9 | 477.8 |
| D3-Noida | 0 | 1.5 | 784.4 | 1.5 | 785.9 |

### km by grade, 36-month limit (fallback, B sections would be labelled 'older imagery'), all drivable (adds unclassified, residential)

| Zone | A | B | C | A+B | total |
|---|---|---|---|---|---|
| D1 | 27.4 | 11.4 | 917.0 | 38.8 | 955.8 |
| D2 | 3.3 | 4.2 | 1262.4 | 7.5 | 1269.9 |
| D3-Gurugram | 0.0 | 13.1 | 2066.6 | 13.1 | 2079.7 |
| D3-Noida | 0 | 1.6 | 2592.7 | 1.6 | 2594.3 |

### Busiest capture months

| Zone | top 3 months (images) | distinct sequences in top month | share of images from top month |
|---|---|---|---|
| D1 | 2026-02 (30,952), 2026-05 (3,021), 2024-08 (2,386) | 313 | 68% |
| D2 | 2026-05 (3,116), 2019-08 (1,576), 2024-12 (1,340) | 14 | 23% |
| D3-Gurugram | 2021-12 (2,396), 2025-08 (1,789), 2025-05 (1,775) | 29 | 20% |
| D3-Noida | 2026-01 (2,520), 2019-02 (840), 2019-03 (237) | 23 | 62% |

### Image stats

| Zone | images | <=12 mo | <=24 mo | <=36 mo | quality null | quality >=0.5 | pano | daylight (sun>=thr) |
|---|---|---|---|---|---|---|---|---|
| D1 | 45,324 | 76% | 76% | 82% | 0% | 85% | 8% | 67% |
| D2 | 13,529 | 34% | 39% | 53% | 0% | 76% | 33% | 92% |
| D3-Gurugram | 11,786 | 9% | 45% | 46% | 0% | 81% | 15% | 93% |
| D3-Noida | 4,049 | 62% | 62% | 68% | 0% | 48% | 0% | 54% |

### Top corridors by A+B km (main network, 24-month limit)


**D1**

| Corridor | A | B | C | A+B / total km |
|---|---|---|---|---|
| Janpath | 3.6 | 0.3 | 1.8 | 3.9 / 5.7 |
| Mother Teresa Crescent | 2.9 | 0.8 | 2.0 | 3.7 / 5.7 |
| Akbar Road | 1.8 | 0.5 | 2.1 | 2.3 / 4.4 |
| Ashoka Road | 1.2 | 0.8 | 2.2 | 2.0 / 4.2 |
| Prithviraj Road | 1.6 | 0.3 | 1.5 | 1.9 / 3.4 |
| Defence Colony Flyover | 1.4 | 0.5 | 0.2 | 1.9 / 2.1 |
| Man Singh Road | 1.1 | 0.5 | 1.0 | 1.6 / 2.6 |
| Jangpura Road Flyover | 0.8 | 0.8 | 0.3 | 1.6 / 1.9 |

**D2**

| Corridor | A | B | C | A+B / total km |
|---|---|---|---|---|
| Feroze Gandhi Road | 0.6 | 0.4 | 0.8 | 1.0 / 1.8 |
| Mahatma Gandhi Marg | 0.5 | 0.3 | 11.0 | 0.8 / 11.8 |
| Shiv Mandir Marg | 0.7 | 0.1 | 0.2 | 0.8 / 1.0 |
| Shaheed Jeet Singh Marg | 0 | 0.7 | 3.1 | 0.7 / 3.8 |
| Veer Savarkar Marg | 0.5 | 0.1 | 0.6 | 0.6 / 1.2 |
| Moolchand Underpass | 0.2 | 0.1 | 0.9 | 0.3 / 1.2 |
| Guru Ravidas Marg | 0 | 0.2 | 7.4 | 0.2 / 7.6 |
| Aurobindo Marg | 0 | 0.2 | 10.9 | 0.2 / 11.1 |

**D3-Gurugram**

| Corridor | A | B | C | A+B / total km |
|---|---|---|---|---|
| Delhi-Gurugram Expressway | 0 | 3.4 | 22.5 | 3.4 / 25.9 |
| Golf Course Extension Road | 0 | 2.2 | 12.1 | 2.2 / 14.3 |
| Sector Road to Sector 56 | 0 | 0.7 | 1.3 | 0.7 / 2.0 |
| Old Delhi Gurgaon Road | 0 | 0.4 | 7.8 | 0.4 / 8.2 |
| Underpass | 0 | 0.3 | 3.5 | 0.3 / 3.8 |
| Old Delhi Gurgaon Road Flyover | 0 | 0.3 | 1.3 | 0.3 / 1.6 |
| Dharm Marg | 0 | 0.1 | 3.2 | 0.1 / 3.3 |
| Vikas Marg | 0 | 0 | 6.2 | 0.0 / 6.2 |

**D3-Noida**

| Corridor | A | B | C | A+B / total km |
|---|---|---|---|---|
| Mahamaya Flyover | 0 | 0.1 | 1.3 | 0.1 / 1.4 |
| शाहिद मंगल पांडेय मार्ग | 0 | 0 | 3.4 | 0.0 / 3.4 |
| pushta Road | 0 | 0 | 1.2 | 0.0 / 1.2 |
| jeetram colony road | 0 | 0 | 2.9 | 0.0 / 2.9 |
| Yakubpur Road | 0 | 0 | 2.1 | 0.0 / 2.1 |
| Vyapar Marg | 0 | 0 | 2.1 | 0.0 / 2.1 |
| Vishwakarma Road Underpass | 0 | 0 | 1.3 | 0.0 / 1.3 |
| Vishwakarma Road | 0 | 0 | 25.1 | 0.0 / 25.1 |

### OSM surface/smoothness evidence (all drivable, share of km)

| Zone | surface tagged | paved-asphalt share of tagged | unpaved/gravel/dirt/ground share of tagged | smoothness tagged | residential+unclassified share of km |
|---|---|---|---|---|---|
| D1 | 27% | 98% | 1% | 2.9% | 71% |
| D2 | 11% | 91% | 1% | 1.5% | 81% |
| D3-Gurugram | 20% | 96% | 4% | 0.3% | 85% |
| D3-Noida | 22% | 98% | 2% | 2.0% | 79% |

## Limits and open issues

- The box edges clip roads; sections cut at a box edge are short. Overlapping flyover, underpass and parallel carriageway ways in OSM can double count a little [Likely].
- GPS and OSM geometry offsets beyond about 6 m sideways make real coverage fail the test; the audit is conservative on that point [Likely].
- Mapillary data was fetched once on 2026-12-08. New captures will change the grades; re-run before the release.
- Mapillary returns the images' computed position and heading; I have not checked that the bounding box search returns all images for a cell below the 2,000 limit [Likely].
- Sun elevation threshold and the null `quality_score` rule are not in the plan (see Method).

## How to reproduce

Needs a venv with `requests python-dotenv pyproj shapely numpy scipy matplotlib pyyaml` (I used `/tmp/covvenv`, not in the repo) and `MAPILLARY_TOKEN` in the environment.

```
python audit/coverage/crawl_mapillary.py D1 77.17 28.57 77.26 28.64 data/raw/mapillary/D1.jsonl   # likewise D2, D3-Gurugram, D3-Noida
python audit/coverage/fetch_roads_d3.py 77.00 28.40 77.10 28.50 data/raw/osm_d3/gurugram.json      # and Noida
python audit/coverage/grade.py && python audit/coverage/summarise.py && python audit/coverage/sensitivity.py
```

`grade.py` takes each zone's box and road file from `rules/open-v0.1.yaml` (`zones.<zone>.bbox` and `zones.<zone>.audit_roads`): `data/raw/osm_delhi_highways.json` for D1 and D2, `data/raw/osm_d3/{gurugram,noida}.json` for D3. These are the files written above, not the task 1.1 network inputs (`zones.<zone>.roads`). Checked on 2026-12-11: a re-run reproduces these results row for row.
