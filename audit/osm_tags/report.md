# OSM `smoothness` and `surface` tags in NCT Delhi (task 0.5)

Run date 2026-12-08. OSM data timestamp 2026-12-08T10:30Z (Overpass base) [Certain].

## Answer

Can the tags serve as a weak outside reference? **`smoothness`: no. `surface`: only as a paved/unpaved flag, not as condition.**

- `smoothness` is on 1,121 ways, 192 km, 0.8% of the drivable network [Certain]. It is mostly `excellent` (117 km) and `good` (37 km). The "bad" end (`bad`, `very_bad`, `impassable`, `very_horrible`) is 14 km in total [Certain]. It is too sparse and too skewed to validate a damage score. A few hundred ways could serve as a spot-check list, nothing more.
- `surface` is on 16,994 ways, 4,075 km, 17.2% of the network [Certain]. 87% of that length is `asphalt`. It describes material, not condition, so it only tells paved from unpaved. About 51% of trunk, primary and secondary km is tagged, against 10.5% of residential [Certain].
- The tags are fresh: 2022-2026 edits dominate [Certain, but see the caveat on recency below]. Mapper-added `smoothness` is a subjective, unverified estimate [Likely]. In Delhi much of it looks like bulk or local-mapper tagging [Guessing].

## Method

- Source: Overpass API (public, generic User-Agent, no personal data). The full-city query timed out, so `fetch_overpass.py` runs a 5x5 bbox grid, filters with `area(id:3601942586)` (relation 1942586, Delhi) and dedupes by way id. Several 502/504 retries across `overpass-api.de` and `maps.mail.ru` were needed. No Geofabrik fallback was needed. A stalled partial download was deleted.
- Drivable = `highway` in motorway, trunk, primary, secondary, tertiary, unclassified, residential, living_street, service, plus the `_link` variants. `track`, `path` and `pedestrian` are excluded. `access=private`, parking-aisle and driveway `service` ways are NOT excluded, so service km is an upper bound.
- Lengths: geometry projected to EPSG:32643, clipped to the Delhi boundary polygon. The polygon is the Nominatim polygon of relation 1942586 (possibly slightly simplified [Likely]).
- Counts are of ways, not segments. A way is counted once, and its clipped length is summed.
- Recency: only the last-edit timestamp of the **way** is available cheaply. It is not the date the tag was added, so it is an upper bound on tag age. Recency is therefore weak evidence of freshness. Per-tag dates would need full history (`attic`/planet history) [Certain].
- Reproduce: `fetch_overpass.py <out>`, then `analyse.py <out> <boundary> audit/osm_tags`, then `summarise.py audit/osm_tags`. analyse and summarise need `pyproj` and `shapely`. Raw JSON is `data/raw/osm_delhi_highways.json` (98 MB). The boundary is `data/raw/delhi_boundary.geojson`.

## Tables

Full tables are below. The same text is in `tables.md`, and per-way rows are in `ways.json`.


### Drivable ways by highway tag (links separate)

| highway | ways | km |
|---|---:|---:|
| residential | 106250 | 14,522.2 |
| service | 26220 | 3,477.2 |
| tertiary | 5733 | 2,295.5 |
| secondary | 3426 | 1,172.2 |
| living_street | 5830 | 563.0 |
| primary | 1223 | 450.8 |
| trunk | 991 | 410.0 |
| unclassified | 1055 | 378.3 |
| motorway | 211 | 106.0 |
| trunk_link | 613 | 100.3 |
| secondary_link | 877 | 63.4 |
| primary_link | 538 | 50.8 |
| motorway_link | 97 | 19.8 |
| tertiary_link | 493 | 15.0 |
| **total** | 153557 | 23,624.6 |

### Drivable ways by class (links merged)

| class | ways | km |
|---|---:|---:|
| motorway | 308 | 125.8 |
| trunk | 1604 | 510.3 |
| primary | 1761 | 501.7 |
| secondary | 4303 | 1,235.6 |
| tertiary | 6226 | 2,310.5 |
| unclassified | 1055 | 378.3 |
| residential | 106250 | 14,522.2 |
| living_street | 5830 | 563.0 |
| service | 26220 | 3,477.2 |
| **total** | 153557 | 23,624.6 |

### Ways with surface=* by value

| surface | ways | km |
|---|---:|---:|
| asphalt | 14298 | 3,535.1 |
| paved | 1064 | 265.9 |
| concrete | 814 | 138.7 |
| unpaved | 319 | 54.5 |
| paving_stones | 373 | 44.5 |
| compacted | 4 | 15.1 |
| dirt | 29 | 5.1 |
| concrete:plates | 20 | 3.8 |
| fine_gravel | 11 | 3.2 |
| ground | 8 | 2.6 |
| cobblestone | 20 | 2.3 |
| gravel | 8 | 1.3 |
| sett | 6 | 0.6 |
| unhewn_cobblestone | 2 | 0.5 |
| earth | 1 | 0.5 |
| sand | 6 | 0.4 |
| mud | 4 | 0.3 |
| concrete:lanes | 1 | 0.2 |
| rock | 3 | 0.1 |
| pebblestone | 2 | 0.1 |
| grass_paver | 1 | 0.1 |
| **total** | 16994 | 4,075.0 |

Share of all drivable length with surface: 17.2% ; share of ways: 11.1%

### surface coverage by class

| class | ways | km | tagged ways | tagged km | % of km |
|---|---:|---:|---:|---:|---:|
| motorway | 308 | 125.8 | 187 | 91.0 | 72.3 |
| trunk | 1604 | 510.3 | 686 | 257.9 | 50.5 |
| primary | 1761 | 501.7 | 873 | 264.6 | 52.7 |
| secondary | 4303 | 1,235.6 | 2025 | 632.1 | 51.2 |
| tertiary | 6226 | 2,310.5 | 1829 | 769.2 | 33.3 |
| unclassified | 1055 | 378.3 | 197 | 85.8 | 22.7 |
| residential | 106250 | 14,522.2 | 8629 | 1,523.6 | 10.5 |
| living_street | 5830 | 563.0 | 335 | 29.1 | 5.2 |
| service | 26220 | 3,477.2 | 2233 | 421.8 | 12.1 |

### surface value x class (km, top values)

| class | asphalt | paved | concrete | unpaved | paving_stones | compacted | dirt | concrete:plates | fine_gravel | ground | cobblestone | gravel |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| motorway | 91.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| trunk | 243.1 | 9.0 | 5.8 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| primary | 259.3 | 3.0 | 2.2 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| secondary | 594.8 | 31.0 | 4.6 | 0.0 | 1.1 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.6 |
| tertiary | 660.7 | 87.7 | 13.2 | 1.4 | 5.3 | 0.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| unclassified | 39.3 | 7.1 | 3.0 | 14.4 | 2.5 | 15.1 | 1.0 | 1.8 | 1.0 | 0.4 | 0.0 | 0.0 |
| residential | 1,298.4 | 92.9 | 80.2 | 25.2 | 18.2 | 0.0 | 2.0 | 1.7 | 1.2 | 0.9 | 0.7 | 0.1 |
| living_street | 15.8 | 2.8 | 3.0 | 1.1 | 5.8 | 0.0 | 0.1 | 0.0 | 0.0 | 0.0 | 0.1 | 0.4 |
| service | 332.7 | 32.4 | 26.7 | 12.4 | 11.6 | 0.0 | 1.0 | 0.3 | 1.0 | 1.3 | 1.4 | 0.3 |

### Ways with smoothness=* by value

| smoothness | ways | km |
|---|---:|---:|
| excellent | 631 | 117.3 |
| good | 259 | 37.4 |
| intermediate | 143 | 23.4 |
| bad | 67 | 11.4 |
| very_bad | 16 | 2.3 |
| impassable | 4 | 0.3 |
| very_horrible | 1 | 0.2 |
| **total** | 1121 | 192.3 |

Share of all drivable length with smoothness: 0.8% ; share of ways: 0.7%

### smoothness coverage by class

| class | ways | km | tagged ways | tagged km | % of km |
|---|---:|---:|---:|---:|---:|
| motorway | 308 | 125.8 | 33 | 20.8 | 16.5 |
| trunk | 1604 | 510.3 | 42 | 15.4 | 3.0 |
| primary | 1761 | 501.7 | 40 | 3.8 | 0.8 |
| secondary | 4303 | 1,235.6 | 100 | 19.3 | 1.6 |
| tertiary | 6226 | 2,310.5 | 67 | 26.4 | 1.1 |
| unclassified | 1055 | 378.3 | 22 | 4.4 | 1.2 |
| residential | 106250 | 14,522.2 | 411 | 63.1 | 0.4 |
| living_street | 5830 | 563.0 | 55 | 4.9 | 0.9 |
| service | 26220 | 3,477.2 | 351 | 34.4 | 1.0 |

### smoothness value x class (km, top values)

| class | excellent | good | intermediate | bad | very_bad | impassable | very_horrible |
|---|---:|---:|---:|---:|---:|---:|---:|
| motorway | 20.8 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| trunk | 13.5 | 1.8 | 0.1 | 0.0 | 0.0 | 0.0 | 0.0 |
| primary | 0.0 | 3.7 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| secondary | 8.1 | 9.7 | 1.4 | 0.0 | 0.0 | 0.0 | 0.0 |
| tertiary | 16.0 | 3.4 | 6.9 | 0.0 | 0.0 | 0.0 | 0.0 |
| unclassified | 1.1 | 0.9 | 1.2 | 1.2 | 0.0 | 0.0 | 0.0 |
| residential | 27.5 | 13.0 | 11.4 | 8.9 | 2.1 | 0.1 | 0.0 |
| living_street | 3.1 | 0.4 | 0.6 | 0.5 | 0.2 | 0.1 | 0.0 |
| service | 27.2 | 4.5 | 1.7 | 0.7 | 0.0 | 0.1 | 0.2 |

Ways with both tags: 1065 (182.0 km)

### Last-edit date of tagged ways (smoothness); way timestamp, not tag timestamp

| year | ways |
|---|---:|
| 2019 | 27 |
| 2020 | 3 |
| 2022 | 25 |
| 2023 | 239 |
| 2024 | 299 |
| 2025 | 203 |
| 2026 | 325 |

### Last-edit date of tagged ways (surface); way timestamp, not tag timestamp

| year | ways |
|---|---:|
| 2012 | 945 |
| 2013 | 18 |
| 2014 | 65 |
| 2015 | 14 |
| 2016 | 102 |
| 2017 | 25 |
| 2018 | 130 |
| 2019 | 218 |
| 2020 | 115 |
| 2021 | 43 |
| 2022 | 3929 |
| 2023 | 1946 |
| 2024 | 3638 |
| 2025 | 2778 |
| 2026 | 3028 |
