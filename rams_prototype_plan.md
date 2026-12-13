---
title: "RAMS Prototype: Complete Build Plan"
subtitle: "A six-week plan to build a working urban Road Asset Management System for one NCR zone"
author: "Mulamatics"
date: "7 December 2026 (working draft; AI model sections revised 11 December 2026)"
---

# How to read this

This is the build plan for the **RAMS prototype**: what we build and demonstrate before any paid pilot. It sits under `rams_solution_plan.md`, which covers the full programme (pilot, nine cities, hand-over), and expands item 2 of that plan's "Next 30 days" ("Prepare a demo"). It draws on `crri_partnership_offer.md` and `research_notes.md`, and adds new research done on 7 December 2026 (Section 3 and Sources).

It is written from two seats:

- **Senior software engineer:** what to build, what to reuse, what breaks later, and what must not be thrown away.
- **Senior pavement and air-quality scientist:** what each number means, how it is validated, and what we must not claim.

Labels follow the partnership offer:

- **[Certain]:** sourced.
- **[Likely]:** strong inference or standard practice.
- **[Guessing]:** our judgement, including every cost, duration and threshold we chose.

---

# 1. Summary

## 1.1 What we will build

A working Web-GIS RAMS for **one NCR zone with about 25–35 km of roads**, which is roughly 300–450 sections of 100 m [Guessing]. For every section the system shows:

1. **Identity:** a permanent section ID, the owner agency, the road class and the cross-section elements.
2. **Pavement condition:** distress measured from our own vehicle camera. It is converted to the **IRC:82 urban condition rating** and to a continuous **Urban Road Condition Index (URCI, 0–100)**.
3. **Ride quality class:** from a phone accelerometer. It is not certified IRI.
4. **Dust Potential Index (DPI, 0–100):** built on the structure of the US EPA AP-42 road-dust equation.
5. **Recommended treatment:** quantity, cost, and the section's rank in a **budget-limited work list**.
6. **Evidence behind every number:** images (faces and number plates blurred), survey date, device, model version and rule version.

## 1.2 What it must prove

Five claims. Each has evidence in the demo (Section 11) and a pass mark fixed before testing (Section 9).

| # | Claim | Evidence shown in the demo |
|---|---|---|
| 1 | Every 100 m of urban road can be located and assigned an owner without km-stones | Network map, section IDs, owner layer, at least 95% of frames placed on the right road link |
| 2 | A low-cost vehicle camera measures distress well enough for network-level screening | AI against two independent expert raters on 40–60 sections; pothole size against tape measurements |
| 3 | The results are repeatable | Two scans three weeks apart, plus a same-day repeat on a 5 km loop |
| 4 | Dust can be ranked road by road, not only by monitoring station | DPI map, plus dust and debris detections in the same categories CAQM flying squads record |
| 5 | The data turns into decisions an engineer would sign | Treatment rules, costed work list, budget scenarios; the rules can be edited by CRRI |

## 1.3 What it will not claim

- It does not give certified roughness (IRI), structural capacity or pothole depth. A single camera cannot see depth.
- It does not give dust emissions in kg. DPI is a ranking until it is calibrated with measured silt loading.
- It does not link a single road section to a monitoring station's PM10 reading. Station PM10 is shown as background only.
- It does not replace CRRI's Network Survey Vehicle (NSV) or FWD. It is the cheap, frequent Tier A of the four-tier plan in `rams_solution_plan.md`.

## 1.4 Time and cost

| Option | Duration | Team time | Cash spend | What you can show |
|---|---|---|---|---|
| **Lean demo** | 3 weeks | 2 engineers (~1.5 person-months) | ₹0.25–1.05 lakh | Map, detections, a simple work list. It cannot answer "how accurate is it?" |
| **Full prototype (recommended)** | 6 weeks | 2 engineers (~3 person-months), plus a part-time pavement advisor and 2 annotators | ₹1.0–2.8 lakh | All five claims, with measured accuracy and repeatability |

All figures are [Guessing].

- **Team time:** we assume about ₹1–1.5 lakh per person-month. Replace this with real salaries.
- **Total cost:** about **₹1.75–3.3 lakh for the lean demo** and **₹4–8 lakh for the full prototype**.
- **Why this is higher than before:** our earlier estimate of ₹1.5–3 lakh priced the lean demo. The extra money buys expert ratings, labelled data, a second scan and validation. Those are the things a CRRI scientist will ask about first.

**Both options follow the same path.** The lean demo is Milestone M1 of the full plan, at the end of Week 3. We can stop there if a meeting comes early or money is short.

## 1.5 Key decisions

| Decision | Choice | Why |
|---|---|---|
| Survey zone | Roads within about 3 km of CRRI on Mathura Road. Alternative: a Gurugram sector cluster | CRRI scientists know these roads. The zone mixes arterial, industrial and residential roads. A CAAQMS air station (Okhla Phase-2) is nearby |
| Main data source | Our own scans. Mapillary only as a supplement and for "how it looked before" | Recent data, one consistent camera, known calibration. Mapillary's terms for commercial use are unclear |
| Capture kit | GoPro HERO13 Black (video and GPS), plus a phone fixed to the car body (accelerometer) | The HERO13 records GPS telemetry. A phone fixed to the body gives a cleaner vibration signal than a windscreen mount |
| Detector | RF-DETR, Small or Medium size (Apache-2.0) | Not Ultralytics YOLO: its AGPL-3.0 licence forces open-sourcing or an enterprise licence |
| Starting training data | RDD2022 India subset (Delhi, Gurugram, Haryana) | The closest open match to NCR roads. Its data licence must be confirmed before commercial use |
| Location referencing | Our own link-node network from OpenStreetMap; 100 m analysis sections; link ID plus offset | Condition is reported per fixed length. Our IDs never depend on OpenStreetMap IDs |
| Map matching | Valhalla Meili (MIT), built on the same OpenStreetMap snapshot | Actively maintained. The alternative, FMM, was last updated in July 2024 |
| Condition index | The IRC:82-2015 Table 5.3 rating computed exactly, plus a URCI anchored to the same thresholds | Compliance with the code, plus a continuous, pothole-sensitive index for ranking |
| Dust index | DPI with the AP-42 structure, shown as an uncalibrated ranking | Physically grounded, with an explicit calibration plan |
| Field audit | ODK Collect plus ODK Central (Apache-2.0) | Free, works offline, widely used. No custom mobile app in the prototype |
| Hosting | One server in an Indian cloud region, plus an offline copy on a laptop | Data stays in India. The demo works without the venue's Wi-Fi |

---

# 2. Who will judge it, and what they will ask

| Viewer | What they care about | Hardest question | Where the prototype answers it |
|---|---|---|---|
| CRRI pavement scientist | Valid measurement | "How do you get % area from a dashcam, and is it repeatable?" | Sections 7.5 and 9: calibrated ground projection, tape check, two scans |
| CRRI pavement scientist | Alignment with the code | "Does your index match IRC:82?" | Section 8.1: the Table 5.3 rating computed exactly as the code says |
| CRRI management | Ownership of the science | "Can our scientists change the weights themselves?" | Section 5.6: rules are versioned configuration; live edit in the demo |
| CAQM Project Monitoring Cell | Dust and agency accountability | "Which agency's roads are dustiest this month?" | Dust map and a list of dust and debris sites by owner |
| Agency engineer | Workload and budget | "What should I fix first with ₹50 lakh?" | Work list with a budget slider |
| Anyone | Privacy and data ownership | "You filmed people on the street?" | Blurring at capture, data hosted in India, the agency owns the data |

Questions a senior scientist will ask, and our honest answers:

1. **"Can you measure pothole depth?"** No. We measure extent only. Depth needs a field check or a 3D sensor. Where IRC severity depends on depth, the field audit records it.
2. **"Is the phone roughness IRI?"** No. It is a ride class. It becomes comparable to IRC roughness only after calibration against CRRI's Roughometer-III or NSV on the same sections.
3. **"How does DPI relate to real dust?"** It follows the AP-42 structure. Its weights are expert judgement until silt samples calibrate them. We show the calibration plan, and optionally a 12-sample feasibility check.
4. **"Whose definitions did the AI learn?"** Ours, written from the IRC:82 Section 7 definitions. A pavement engineer checks the labels.
5. **"Does this replace the NSV?"** No. On arterials the NSV is the reference. This is the cheap, frequent tier that covers every street.

---

# 3. What the research changed

These findings come from sources read on 7 December 2026. Each one changes the design.

## 3.1 IRC:82 defines the urban rating we must produce

IRC:82-2015 Table 5.3 rates urban roads on the percentage of area showing each distress [Certain]:

| Defect | Good (rating 2.1–3) | Fair (rating 1.1–2) | Poor (rating 1) |
|---|---|---|---|
| Cracking (% area) | < 5 | 5–15 | > 15 |
| Ravelling (% area) | < 5 | 5–10 | > 10 |
| Potholes (% area) | 0 | > 0 and ≤ 0.5 | > 0.5 |
| Settlement (% area) | < 1 | 1–5 | > 5 |
| Rut depth (mm, 3 m straight edge) | < 5 | 5–10 | > 10 |

The same code also says [Certain]:

- Urban roads should be surveyed **twice a year, before and after the monsoon**.
- A visual survey is done from a vehicle at about 5 km/h, plus walking at critical spots.
- **Preventive maintenance** comes before the rating drops to 2. **Periodic renewal** comes at about 2.
- Urban roughness limits are 1,800, 2,600 and 3,400 mm/km for Good, Fair and Poor (Table 5.5). These are in mm/km, the unit of the Indian bump integrator, not IRI in m/km [Likely].

**Design consequence:**

- The AI must output **% of section area for each distress type**, because that is what the code rates.
- Our two-scan cycle matches the code's pre- and post-monsoon surveys.

## 3.2 The code's combined rating under-penalises potholes; we should raise this with CRRI

IRC:82-2015 Appendix 4 combines the ratings [Certain about the text]:

- **Weights:** cracking 1.0, ravelling 0.75, potholes 0.5, shoving 1.0, patching 0.75, settlement 0.75, rut depth 1.0.
- **Final rating:** the plain average of the weighted ratings.

Applied to the urban parameters, our arithmetic shows two problems:

- **Even a perfect road scores only about 2.4**, not 3.
- **A road with 2% of its area in potholes, and nothing else wrong, scores 2.2, which is still "Good".** Potholes carry the lowest weight of all.

**Design consequence:**

- Compute the code's rating exactly, for compliance.
- Rank roads with URCI, which treats potholes as safety-critical (Section 8.2).
- Ask CRRI whether IRC:82-2023 changed this. The IRC catalogue lists a 2023 revision [Certain], but we used the 2015 text.

## 3.3 The best published AI is still weak on Indian roads

**About the RDD2022 India subset** [Certain]:

- **Size:** 9,665 images.
- **Where:** captured on roads in Delhi, Gurugram and Haryana.
- **How:** a smartphone in a car, at 960×720 pixels.
- **Labels:** potholes 3,187; alligator cracks 2,021; longitudinal cracks 1,555; **transverse cracks only 68**.

**The CRDDC 2022 challenge** [Certain]:

- The winning team scored F1 0.770 across all six countries, but **only 0.583 on India**.
- The 10th and 11th teams scored about 0.42 on India.

**Design consequence:**

- Detection on single frames will be imperfect. Rely on section-level aggregation, a human review queue and honest accuracy reporting.
- Merge longitudinal and transverse cracks into one "linear crack" class for training, and work out the direction afterwards from the shape.

## 3.4 The model licence matters for a government product

- **Ultralytics YOLO is AGPL-3.0.** Ultralytics says internal tools and commercial services need its Enterprise licence [Certain].
- **RF-DETR's code and every segmentation size from Nano to 2XL are Apache-2.0**, since release 1.4.1 (30 January 2026). Only some detection sizes (Atto, Femto, Pico, XL, 2XL) and the `rfdetr[plus]` extra use Roboflow's own Platform Model License [Certain, checked 11 Dec 2026].
- **One residual risk:** RF-DETR-Seg was pretrained on Objects365, whose terms say "academic purpose only". A written statement from Roboflow is being sought (open-data plan Section 16.2).

**Design consequence (revised 11 December 2026):**

- **Objects:** RF-DETR segmentation, Large to 2XL, for potholes, patches, edge breaks, debris and point assets.
- **Areas:** a DINOv2-based semantic model for road surface, cracked area, ravelling and dust (open-data plan Section 3.13).
- No Ultralytics code in the product.

## 3.5 Data licences need a register

| Data | Licence | Status |
|---|---|---|
| Mapillary images | CC BY-SA | Mapillary's terms add conditions for commercial use [Certain] |
| India Driving Dataset (IDD) | Described as for research | Commercial use not confirmed [Certain] |
| RDD2022 | Code is MIT; data licence not confirmed | Not confirmed [Certain] |
| OpenStreetMap and Overture transportation | ODbL | ODbL is share-alike [Certain] |

**Design consequence:**

- The prototype uses these sources for demonstration, with attribution [Likely acceptable].
- Before any paid deployment, confirm each licence or retrain on our own data.
- Keep OpenStreetMap-derived geometry in tables separate from condition data, to limit ODbL share-alike exposure [Likely]. Get a legal check before the pilot.

## 3.6 Road-dust physics gives the DPI its structure

**The equation.** US EPA AP-42 Section 13.2.1 (January 2011) [Certain]:

**E = k × (sL)^0.91 × (W)^1.02**

- **E:** particle emission per vehicle-kilometre.
- **k:** a size factor; for PM10, k = 0.62 g/VKT.
- **sL:** silt loading in g/m². Silt is the loose surface material of 75 µm or less, measured by sieving through a 200-mesh screen (ASTM C-136).
- **W:** the average weight of the whole traffic stream, in tons.

**The equation's range** [Certain]:

- It was fitted for silt loading between 0.03 and 400 g/m².
- US default background levels are only 0.03–0.6 g/m².

**What Delhi studies report:**

- **Dust deposition** of about 3, 25 and 44 g/m² per day on low-, medium- and high-traffic roads [Certain that this was reported].
- **Average silt loading:** a secondary summary cites 14.47 g/m² for Delhi, from a February 2025 study by CSIR-NEERI and CSIR-CRRI [Likely; we have not read the report itself].

**Design consequence:**

- Emissions scale almost linearly with silt loading and with traffic. DPI should therefore multiply a silt-loading proxy by traffic and by vehicle weight, not just add up a checklist.
- **CRRI co-authored that 2025 road-dust study** [Certain that it exists]. Its measured silt data could calibrate our DPI, so this is a key request to CRRI.

## 3.7 CAQM's inspections already define what "dusty road" means in practice

CAQM flying squads record **visible road dust** and **construction and demolition (C&D) waste** violations road stretch by road stretch [Certain that this was reported]:

- 17 violations on 35 km of Ring Road in October 2026.
- 34 violations in an April 2026 drive.
- 321 road stretches inspected in November 2025.

CAQM has also considered fixed dust sensors on roads [Certain that this was reported, November 2025].

**Design consequence:**

- Add detection classes for loose dust or sand and for C&D waste.
- Add a "flying squad view" that lists these sites by owner agency. This makes the prototype useful to CAQM straight away, regardless of the pavement science.

## 3.8 Legal and practical rules for filming roads

- **Geospatial guidelines (2021):** street-view and terrestrial mobile mapping surveys are allowed **only for Indian entities** [Certain]. Mulamatics qualifies [Likely; confirm in writing]. Keep a compliance note.
- **Data protection:** the Digital Personal Data Protection Rules were notified in November 2025. Most duties apply from about 13–14 May 2027 [Certain]. Faces and number plates in our images are personal data [Likely]. Blur them at capture now; it will be mandatory by the time of the pilot.
- **GRAP pollution rules:** CAQM revised the Graded Response Action Plan in September 2026. Stage III bars BS-III petrol and BS-IV diesel light vehicles in Delhi and nearby high-traffic districts [Certain]. Use a BS-VI or CNG survey car, so that a GRAP order cannot stop a scan.
- **Road ownership in Delhi:**
  - PWD Delhi maintains roads with a right of way of 60 feet and above [Likely; several secondary sources].
  - PWD publishes a page for each of its roads with right of way, lanes, length and division [Certain].
  - Seed the owner layer with this rule and record its source and confidence.

## 3.9 Phone roughness is fragile and must stay transparent

- **Accuracy varies:** it depends strongly on the mount, the phone model and speed. One urban study reports R² = 0.72 against a reference [Certain].
- **RoadLab Pro is closed:** a 2026 preprint states that its algorithms are not public [Certain].

**Design consequence:** use our own simple, documented method. Output a class, not IRI. Calibrate it against CRRI's Roughometer-III.

## 3.10 Few published figures exist for single-camera pothole size

Methods exist that project the camera image onto the road plane (inverse perspective mapping), but we found few published error figures [Certain that we could not find them].

**Design consequence:** measure our own error by taping 20–30 potholes.

---

# 4. Scope

## 4.1 In scope

| Module | Content |
|---|---|
| **P1. Network and referencing** | Link-node network, 100 m sections, road class, owner, right of way, pavement type |
| **P2. Capture and processing** | Camera and phone runs, time sync, GPS-to-road matching, blurring |
| **P3. Detection** | Pavement distress, dust and debris, point assets (manholes, speed breakers), road-surface types |
| **P4. Indices** | IRC:82 rating, URCI, ride class, DPI, plus exposure for prioritisation |
| **P5. Decision support** | Treatment rules, quantities, costs, prioritisation, budget scenarios |
| **P6. Web app** | Map, section page, agency and CAQM views, rules editor, review queue, exports (CSV, Excel, GeoJSON, Shapefile) |
| **P7. Ground truth** | Expert ratings, pothole tape measurements, ODK field audit, an optional silt check |
| **P8. Validation report** | The pre-agreed tests and their results |

## 4.2 Out of scope, and where each item goes

| Item | Where it goes |
|---|---|
| Importing CRRI's NSV and FWD data | Pilot Step 1. If CRRI shares one sample file, we build one adapter as a bonus |
| Deterioration models and multi-year plans | Year 2–3, once repeat surveys exist |
| Concrete (rigid) pavement | Flagged "rigid, not rated in v0" |
| Our own mobile app, complaint feeds, multi-agency login | Pilot |
| More than one zone, or the nine cities | Pilot and scale-up |

## 4.3 Choosing the zone

**Criteria:**

- About 25–35 km of road centreline.
- At least three road classes and two owner agencies.
- Some dust hot spots, such as industrial roads or construction.
- A CAAQMS air station within about 3 km.
- Safe to drive at 15–30 km/h.
- Familiar to CRRI scientists.
- Bonus: Mapillary coverage, to show "how it looked before".

**Recommendation: Zone A, the roads within about 3 km of CRRI on Mathura Road** [Guessing on the exact extent; confirm in Week 0].

- It should include the arterial (Mathura Road), industrial roads in Okhla and residential colony roads.
- The DPCC air station at Okhla Phase-2 exists [Certain] and is likely within a few kilometres [Likely].
- CRRI's scientists can judge our map at a glance because they know these roads.

**Alternative: Zone B, a Gurugram sector cluster**, if the Haryana agreement team is the first audience.

**Week 0 checks before deciding:**

1. A 2-hour drive around the zone.
2. Mapillary coverage and image dates.
3. Completeness of the OpenStreetMap road network.
4. The PWD road list for the zone.

---

# 5. System design (senior software engineer)

## 5.1 Principles

1. **The hard parts are referencing, time sync and traceability, not the AI.** Build those first and build them well.
2. **Reuse open source for everything that is not specific to a RAMS:** detection, map tiles, field forms, labelling, map matching. Write our own code only for the RAMS core: the referencing model, aggregation, indices, decision rules and the user interface.
3. **Every number can be recomputed from the raw inputs with one command**, and records which data, model and rule versions produced it.
4. **Science is configuration.** Thresholds, weights and treatment rules live in versioned YAML files that a scientist can read and edit.
5. **The prototype and the pilot use the same code.** No step in the final pipeline exists only in a notebook.
6. **Keep the infrastructure boring:** one database, one server, Docker Compose. No Kubernetes, no microservices, no streaming.

## 5.2 How the pieces fit together

```
FIELD                       PROCESSING (batch jobs, Python)                 SERVING
-----                       -------------------------------                 -------
GoPro HERO13 --video+GPS--> [1 ingest] -> [2 sync + sample] -> [3 blur]
Phone (IMU)  --CSV--------> [1 ingest]
ODK Collect  --forms------> ODK Central -------------------------------+
Mapillary    --images-----> [4 map-match: Valhalla] -> [5 detect + segment: RF-DETR]
                                                  |
                                                  v
                            [6 ground projection + de-duplication]
                                                  |
                                                  v
                            [7 aggregate per 100 m section] --------> PostgreSQL
OSM extract  --> [network build + referencing] ---------------------> + PostGIS
PM10 (CPCB/OpenAQ), population, satellite greenness ---------------->    |
                            [8 indices + rules, read from YAML] <-------+
                                                                         |
                                       Martin (map tiles)    FastAPI (data API)
                                                  \              /
                                              React + MapLibre web app

Object storage: raw video (restricted, deleted after 30 days),
                blurred frames, detection crops
```

## 5.3 Components

| Part | Choice | Licence | Notes |
|---|---|---|---|
| Database | PostgreSQL 16 + PostGIS 3 | PostgreSQL / GPL-2.0 [Certain for PostGIS] | GPL applies to distributing PostGIS itself, not to our server use [Likely] |
| Network build | osmium + Python (shapely, pyproj) on a Geofabrik extract | Data under ODbL | Snapshot date recorded |
| Map matching | Valhalla Meili | MIT [Certain] | FMM (Apache-2.0) as fallback; less active |
| GoPro telemetry | gopro/gpmf-parser | Apache-2.0 [Certain] | Reads GPS and IMU from the video file |
| Frame extraction | FFmpeg (command line) | LGPL/GPL | Used as a tool, not linked |
| Blurring | EgoBlur (faces, number plates) | Apache-2.0 [Certain] | Reports over 90% recall on benchmarks [Certain]; we spot-check |
| Detection and masks (objects) | RF-DETR segmentation, Large to 2XL; the `rfdetr` package without the `[plus]` extra | Apache-2.0 [Certain] | Seg-Max and `rfdetr[plus]` not used |
| Road surface and cracked area | EoMT, or a DPT head, on a DINOv2 backbone, trained on our own labels | MIT / Apache-2.0 [Certain] | Never start from Cityscapes, ADE20K or Mapillary Vistas checkpoints: their data is non-commercial |
| Labelling | CVAT, self-hosted, with assisted polygons | MIT [Certain] | |
| Field audit | ODK Collect + ODK Central | Apache-2.0 [Certain for Central] | Offline forms on Android |
| Data API | FastAPI | MIT [Certain] | |
| Map tiles | Martin, served straight from PostGIS | Apache-2.0 [Certain] | |
| Web map | MapLibre GL JS + React | BSD-3-Clause [Certain] | |
| Basemap | Self-hosted OpenStreetMap-based tiles | ODbL data | No paid map keys needed |
| Job running | Python command-line tool + Makefile; every step can be re-run safely; a run manifest file | — | Add a workflow tool only in the pilot, if needed |
| Server | 1 virtual machine (8 vCPU, 32 GB RAM, 1 TB SSD) in an Indian region, plus S3-compatible storage | — | Same Docker Compose setup on a laptop for the demo |
| GPU | Rented by the hour in India, or a local GPU | — | E2E Networks lists NVIDIA L4 GPUs at about ₹50–70 per hour on a guide page [Likely; confirm] |

## 5.4 Location referencing

**Network and IDs:**

- **Source:** an OpenStreetMap snapshot with its date recorded. We keep only drivable road classes.
- **Links:** roads are split at junctions. Each direction of a divided road is its own link, because OpenStreetMap maps them as separate one-way ways. An undivided road is one link, with left and right recorded for roadside elements.
- **IDs are ours:** each link gets our own ID, with a cross-reference table to OpenStreetMap way IDs and the snapshot date. OpenStreetMap IDs change when people edit the map, so they are never used as keys.
- **Distances:** measured in metres along each link, using the UTM zone 43N projection (EPSG:32643), which covers Delhi. Geometry for display is stored in WGS84 (EPSG:4326).

**Sections and events:**

- **Sections:** each link is cut into 100 m sections. A leftover piece under 50 m joins the previous section. The section ID is the link ID plus a sequence number. Sections are the unit we rate, report and rank.
- **Events:** point events (link ID, distance) and range events (link ID, from, to). Geometry corrections then never break history.

**Attributes and flags:**

- **Attributes with provenance:**
  - **Road class:** mapped from OpenStreetMap classes to the IRC:86 urban classes, then checked by hand.
  - **Owner:** from a rule, the agency's road list and manual correction. Source and confidence are stored.
  - **Others:** right-of-way width, lanes and pavement type.
- **Flags:**
  - "Under flyover": GPS is degraded there.
  - "Rigid pavement": not rated in v0.
  - "Not observed".

## 5.5 Processing steps

| Step | What happens |
|---|---|
| 1. Ingest | Register the run: device, operator, vehicle, weather, start and end time in UTC. Checksum the files. Store raw files in a restricted bucket |
| 2. Sync and sample | Read GoPro GPS and phone motion data; align both on GPS time. Take one frame **every 3 m of travel**, not every few seconds. Skip frames below 5 km/h so that queues do not create duplicates |
| 3. Blur | Run EgoBlur on every frame we keep for display. Delete raw video 30 days after its outputs are checked [Guessing on retention] |
| 4. Map match | Valhalla matches each GPS point to an OpenStreetMap way. We then project the point onto our link geometry to get link ID, distance, heading and a confidence score. Low-confidence points are rejected and their sections flagged |
| 5. Detect | RF-DETR finds potholes, patches, edge breaks, debris and point assets in the road part of each frame. A second, DINOv2-based model marks areas: paved road, unpaved soil, footpath, vegetation, loose dust, ravelling and cracked area |
| 6. Project and de-duplicate | A calibrated camera-to-road transform turns each detection into a footprint in metres on the road. We use only the zone 3–15 m ahead [Guessing]. Footprints of the same defect seen in several frames are merged into one defect |
| 7. Aggregate | For each section: area of each distress divided by the observed paved area, giving %; pothole count; share of length with unpaved edge; area of loose dust; count of debris sites; share of the section observed |
| 8. Indices and rules | IRC rating, URCI, ride class, DPI, treatment, cost and priority. Each result carries the hash of the rule version used |

Each step writes its own table keyed by run ID, and re-running a step replaces only its own outputs. `make rebuild` reproduces every number from the raw data.

## 5.6 Science as configuration

Thresholds, weights, treatment rules and unit rates live in YAML files (Appendix B):

- **Versioning:** a change creates a new version. Every result stores the version that produced it.
- **Traceability:** the web app shows which version produced each number.
- **Comparison:** the app can compare two versions, for example "what changes if we use CRRI's weights?".
- **Ownership:** CRRI scientists own these files in the pilot; we own the code that reads them.

## 5.7 Privacy and security

- Faces and number plates are blurred before any image is shown or leaves the processing machine. We spot-check 200 blurred frames for misses.
- Raw video sits in a restricted, encrypted bucket and is deleted after 30 days.
- The database holds no personal data. The field app records only a surveyor ID.
- Hosting is in India, with login required. There are two roles in the prototype: viewer, and scientist (can edit rules).
- A compliance folder in the repo holds:
  - The geospatial guidelines note (Indian entity).
  - The data protection readiness note.
  - The licence register.
  - The attribution list (OpenStreetMap, Mapillary, RDD2022).

## 5.8 A demo that cannot fail on the day

- The full system runs on a laptop with local map tiles and images.
- We also carry a screen recording of the demo, and a printed one-page map.

## 5.9 Testing

| Test | What it checks |
|---|---|
| **Unit tests** | Referencing functions on synthetic roads: splitting, projecting, distances at link ends, one-way roads |
| **Golden test** | The worked example in IRC:82-2015 Appendix 4 must reproduce exactly: inputs 9, 8, 0, 0.09, 5, 4 and 9 give a final rating of 1.3, "Fair". This proves our rating engine follows the code |
| **Model tests** | An evaluation harness on a frozen test set taken from separate road blocks; results are versioned |
| **End-to-end test** | A 1 km sample run passes through the whole pipeline on every code change |

---

# 6. Field data collection

## 6.1 Equipment

| Item | Choice | Notes |
|---|---|---|
| Camera | GoPro HERO13 Black. It records GPS telemetry [Certain] | 2.7K or 4K at 30 fps; linear lens (no fisheye); mounted inside the windscreen, centred and as low as possible |
| Phone | Fixed rigidly to the car body (floor or centre console) | Logs accelerometer and GPS to CSV with UTC time, at 100 Hz or more. Test two logging apps in Week 0 |
| Vehicle | The same car for every run, BS-VI or CNG, tyres at a fixed pressure | The same car matters for the ride class |
| Field kit | Calibration checkerboard, measuring tape, measuring wheel, cones, reflective vests, authorisation letter | |

**Fallback without a GoPro:** one phone records video and GPS on the windscreen, and a second phone on the car body records motion.

## 6.2 Calibration

Calibrate once per mounting, and re-check before each scan.

| What | How | Check |
|---|---|---|
| Lens | Film a checkerboard and calibrate with OpenCV | Reprojection error below 0.5 pixels [Guessing] |
| Camera-to-road transform | Measure camera height and tilt. Then mark a 3 m × 10 m rectangle on a flat, empty lot and solve the image-to-road transform from it | Five known distances measured in the image fall within ±3% [Guessing] |
| Time sync | Film the phone's UTC clock at the start of each run | Visual check of the alignment |
| Mount position | Mark the mount position with tape, so it goes back exactly | — |

## 6.3 Driving protocol

- **Time of day:** 11:00–15:00. This avoids winter fog, low sun and long tree shadows. Shadows are the commonest false crack [Likely].
- **Dry roads only:** no scan within 24 hours of rain [Guessing].
- **Speed and lane:**
  - 15–30 km/h, held steady.
  - Leftmost through lane, which carries the heaviest vehicles; condition surveys usually use it [Likely].
  - Both directions on divided roads.
- **Run sheet:** fill one for every run (Appendix E): route, times, weather and anything unusual.
- **Scan schedule:**
  - Scan 1 in Week 1 and Scan 2 in Week 4: same route, same equipment.
  - In Week 1, also drive a 5 km loop twice on the same day, to measure pure repeatability.
- **Effort:** about 60–70 km of carriageway per scan, which is 1.5–2 days of driving [Guessing].

## 6.4 Roadside audit (Tier D)

- **Desk audit:** an annotator records roadside elements for every section from our own images, in about 1 minute per section. Elements: footpath, kerb, drain, unpaved edge, greening, debris, visible utility cuts, signs of waterlogging.
- **Field check:** an ODK form checks a random 20% of sections in the field. This measures how reliable the desk audit is.

## 6.5 Expert ground truth

- **Sample:** 40–60 sections of 100 m.
  - Split across road classes and across the condition bands predicted by the starting model, so that bad roads are not under-sampled.
- **Raters:** two raters work independently, in the style of IRC:82 Appendices 1–2.
  - Each walks the section and estimates % area for cracking, ravelling, potholes, patching and settlement.
  - Each counts potholes and rates the section per Table 5.3.
  - Rater A is our pavement advisor. Rater B is a second engineer, ideally a CRRI scientist.
  - **Raters do not see the AI's output.**
- **Pothole tape check:** measure 20–30 potholes with a tape (length, width, and depth for later use). Record GPS and a photo for each.
- **Effort:** 2–3 field days for two people [Guessing].

## 6.6 Optional: silt loading feasibility check (about 12 samples)

- **Method,** per AP-42 Appendices C.1 and C.2 [Certain on the method]:
  - Vacuum and brush a measured strip across the lane.
  - Dry the sample and sieve it through a 200-mesh (75 µm) screen.
  - Silt loading = silt mass ÷ area.
- **Where:** only on low-traffic roads, with cones and permission. Arterials need traffic management by the agency.
- **Lab:** a university or college soil lab for drying and sieving [Guessing on availability].
- **What it gives:** whether DPI ranks the sites in the same order as measured silt loading (Spearman ρ). With n = 12 this is a feasibility check, not a calibration.
- **Better source:** ask CRRI for silt data from its 2025 study with NEERI.

## 6.7 Safety and permissions

- Two-person crew. Never stop in a live lane.
- Pothole measurements only in daylight, on local roads or shoulders, with cones.
- Carry an authorisation letter on company letterhead stating the purpose. No drones.
- Do not deliberately film people, and do not film inside private property.

---

# 7. AI pipeline (senior ML engineer with the pavement scientist)

## 7.1 What the model detects

**Distress and dust objects** (instance masks, so that area can be measured):

| Class | Maps to | Why it is a class |
|---|---|---|
| Pothole | RDD D40; IRC:82 "disintegration" | Safety and the IRC rating |
| Alligator crack | RDD D20; IRC:82 7.3.3 | IRC rating; may signal a structural problem |
| Linear crack | RDD D00 and D10; IRC:82 7.3.4–7.3.5 | IRC rating. Direction is worked out afterwards, because India has few transverse-crack labels |
| Patch | IRC Table 5.1 "patching" | Records past repairs and utility-cut restorations |
| Edge break | IRC:82 "edge breaking" | Condition, and a dust source |
| Loose dust or sand | CAQM "visible road dust" | DPI, and the CAQM view |
| C&D waste or debris heap | CAQM "C&D waste" | DPI, and the CAQM view |
| Manhole or cover | Point asset | Inventory. Also the commonest false pothole, so learning it reduces confusion |
| Speed breaker | Point asset | Inventory. Also excluded from the ride calculation |

**Road-surface segmentation:** paved road, unpaved soil, footpath, vegetation, other.

**Ravelling is hard to detect reliably from a moving car** [Likely]. In v0 it comes from the expert and field audit. An AI attempt is a stretch goal.

## 7.2 Labelling guide

- **Content:** a two-page guide with example photos for each class, tied to the IRC:82 Section 7 definitions. Written in Week 0 by the pavement advisor and the ML engineer.
- **Polygons:** used for classes measured by area (pothole, alligator, patch, edge break, dust, debris).
- **Boxes:** used for point assets.
- **Linear cracks:** drawn as centreline polylines, not boxes. On the ground they count as length × 0.2 m.
  - This is a project convention borrowed from China's JTG 5210-2018. IRC:82 records affected area as L × B but has no length-to-area rule (open-data plan Section 7.6).
  - The pilot tape-measures L × B for 30–50 cracks, the way a surveyor would, to test the 0.2 m width.
- **Camera set-up decides area accuracy:** a calibrated camera with a measured camera-to-road transform gives an exact ground projection. That matters more for IRC:82 % area than the choice of model.
- **Confusion list:** each class lists its common look-alikes (Appendix C).

## 7.3 Data strategy

**Starting point:**

1. Begin from RF-DETR's general pre-trained weights.
2. Train on all of RDD2022, giving extra weight to India.
3. Train again on our NCR labels.

**NCR labels:**

- **Volume:** 2,500–3,000 frames from Scan 1, plus about 300 Mapillary frames for variety.
- **How frames are chosen,** with help from the RDD-trained model [Guessing on the split]:
  - 40% frames where the model predicts damage.
  - 30% random frames.
  - 30% hard negatives: tree shadows, manholes, wet patches, oil stains, tyre marks, road markings, speed breakers.
- **How they are labelled:**
  - CVAT pre-fills labels from the model, with assisted polygon drawing.
  - Annotators correct them.
  - The advisor reviews 10% of frames, plus every frame flagged "unsure".

**Train and test split:**

- **Split by geography, not by frame:**
  - Links are grouped into contiguous blocks, divided 70/15/15 into training, validation and test.
  - All of Scan 2 is used only for testing.
  - Frames of the same physical defect never appear in both training and test. Random frame splits leak, because neighbouring frames show the same defect.
- **The test set is frozen in Week 3.** We score it once, at the end.

## 7.4 Training

- **Image input:** crop the road part of the frame, roughly the lower 55%, at full resolution, and tile it if needed. Thin cracks disappear when the whole frame is shrunk [Likely].
- **Budget:** about 30–60 GPU-hours across 3–4 experiments [Guessing].
- **Model size:** Small or Medium, chosen in Week 3 on validation results.

## 7.5 From detections to section numbers

1. **Ground projection.** The calibrated camera-to-road transform turns each detection mask into a footprint in metres.
   - It assumes a flat road, so we use only the zone 3–15 m ahead, where each pixel covers a small area.
   - Tilt under braking is corrected with the phone's motion data.
2. **De-duplication.** With a frame every 3 m and a 12 m measuring zone, each defect is seen about 3–5 times. Footprints that overlap on the ground are merged into one defect, with an averaged area and a confidence score.
3. **Section %.** For each distress: the merged defect area divided by the observed paved area. Paved area comes from segmentation inside the measuring zone.
4. **Coverage.** Observed length ÷ section length. A single camera sees about 1–1.5 lanes, so the result is "condition of the surveyed lane", as with a survey vehicle [Likely]. The app says so on multi-lane arterials.
5. **Review queue.** Low-confidence detections go to a queue in the web app (accept, reject or relabel). Corrections feed the next training round.

## 7.6 Metrics

| Level | Metric |
|---|---|
| Object | Precision, recall and F1 per class at IoU 0.5 on the test set; AP50 as a secondary figure |
| Pothole size | Mean absolute percentage error, and a Bland–Altman plot, against tape measurements |
| Section distress | Lin's concordance correlation between AI and expert % area |
| Condition band | Quadratic-weighted kappa, AI against each rater. Compared with rater against rater, which is the human ceiling |
| Failures | A gallery of typical errors (shadows, wet patches, faded patches), shown in the demo |

---

# 8. Indices (senior scientist)

## 8.1 IRC:82 urban rating, computed exactly as the code says

- **Per distress:** a rating from Table 5.3, interpolated linearly inside the Good and Fair bands. Poor is 1.
- **Overall:** the weighted average from Appendix 4.
  - Only parameters we actually measured are averaged.
  - Rut depth and settlement show as "not measured"; they are never assumed to be good.
  - The page lists which parameters were included.
- **Warning flag:** shown when potholes are Poor but the overall rating comes out Good (the issue in Section 3.2).

## 8.2 URCI v0, 0 to 100 [Guessing; CRRI decides the final form]

**Deduct values.** Each distress gets a deduct value from its % area, using a straight-line curve fixed at the IRC thresholds:

- **One distress alone at the Good/Fair threshold** gives a deduct of 30, so URCI is 70.
- **One distress alone at the Fair/Poor threshold** gives a deduct of 60, so URCI is 40.
- **For potholes,** any pothole at all already gives a deduct of 30, because the code makes any pothole at least Fair.
- **Patching and edge break** have no urban IRC thresholds, so we give them lower deducts (Appendix B).

**Combining.** Sort the deducts from largest to smallest. Then:

URCI = 100 − (largest deduct + 0.5 × second largest + 0.25 × the rest)

The result is floored at 0. This borrows the idea behind the PCI "corrected deduct" without its tables.

**Bands:**

| URCI | Band |
|---|---|
| 70 and above | Good |
| 40–69 | Fair |
| Below 40 | Poor |

**Properties:**

- For a road with a single distress, the URCI band matches the IRC band exactly, by construction.
- With several distresses, URCI is stricter than the code's average. That is intended.

**Safety override:** potholes above 0.5% of the area on an arterial or sub-arterial road make the section a **must-do**.

## 8.3 Ride quality class

- **Signal:** vertical acceleration from the body-mounted phone, with gravity removed and filtered (about 0.5–20 Hz [Guessing]). We take its root-mean-square, adjusted for speed.
- **What is used:** only stretches driven at 15–40 km/h. Speed breakers (detected as spikes and confirmed by the camera) and junction stops are excluded.
- **v0:** four classes, set by quartiles.
- **After calibration:** once CRRI runs its Roughometer-III or NSV on the same sections, the classes map to the IRC Table 5.5 roughness bands of 1,800, 2,600 and 3,400 mm/km.
- **Use:** shown separately and **not used in URCI v0**.

## 8.4 Dust Potential Index v0

DPI follows the AP-42 structure: emission per vehicle-km rises with silt loading^0.91 and with vehicle weight^1.02.

**1. Silt proxy S (0 to 1) per section.** A weighted sum of:

- Loose dust or sand on the road (% area).
- Unpaved edge (share of section length, both sides).
- Edge break (share of length).
- C&D waste (present or not).
- Kerb and footpath gaps (share of length).
- Minus a credit for vegetation cover.

The weights come from the advisor and CRRI [Guessing in v0].

**2. Traffic V.** Vehicles per day by road class, as an assumed default until counts exist [Guessing].

**3. Weight index W.** A relative index by road class, higher on industrial roads [Guessing].

**4. Raw score.**

DPI_raw = f(S) × W^1.02 × V × section length

- f turns the proxy into an estimate of sL^0.91 once silt samples exist. In v0, f(S) = S.
- Applying the 0.91 exponent to a unitless proxy would pretend to a precision we do not have, so we wait for calibration.

**5. DPI.** The percentile rank of DPI_raw across the zone, from 0 to 100.

**What we report and add:**

- **Ranking only, not kg per day**, until S is calibrated against measured silt loading with a log-log fit.
- **Exposure (used for priority, not inside DPI):**
  - People within 250 m, from WorldPop's 100 m population grid [Likely CC BY 4.0; confirm].
  - Schools and hospitals from OpenStreetMap.
- **Background:** hourly PM10 from the nearest CAAQMS station, through the OpenAQ API with a free key, or the CPCB portal. Shown as a time series and a station marker, with no section-level claims.

## 8.5 Showing uncertainty

Every index shows its coverage (% of the section observed), the model confidence and the data age. A section less than 60% observed shows "insufficient data" [Guessing], not a number.

---

# 9. Validation plan (pass marks fixed before scoring)

We write the targets down in Week 2, before the test set is scored, and share them with CRRI if it is engaged. **All targets are [Guessing]; CRRI sets the real ones in the pilot.** Missed targets go in the report with reasons; they are not hidden. Confidence intervals come from bootstrapping over sections.

| What | How | Target |
|---|---|---|
| Referencing | 300 random frames checked by hand: right link? right 100 m section? | ≥ 95% right link; ≥ 90% right section |
| Pothole detection | Recall and precision on the test set, for potholes 0.3 m or wider | Recall ≥ 0.80; precision ≥ 0.70 |
| Pothole size | Camera estimate against tape, 20–30 potholes | Mean absolute % error ≤ 30% |
| Section distress | AI against expert % area (Lin's concordance) | ≥ 0.6 for cracking and potholes |
| Condition band | Weighted kappa: AI against rater, compared with rater against rater | AI kappa ≥ 0.6, and within 0.1 of the human kappa |
| Repeatability | Same-day repeat on the 5 km loop: intraclass correlation of URCI | ≥ 0.85 |
| Stability | Scan 1 against Scan 2, on sections with no works done between scans | Intraclass correlation ≥ 0.75; ≤ 15% of sections change band |
| Decision stability | Overlap of the top-20 work list between scans | ≥ 70% |
| DPI (if silt samples are taken) | Spearman ρ, DPI against measured silt loading, n ≈ 12 | Report only; ρ > 0.5 is encouraging |
| Ride class (if CRRI runs a Roughometer) | Spearman ρ against the roughometer reading | Report only |

**Sample size:** with about 50 sections, kappa has a 95% interval of roughly ±0.15 [Likely]. The prototype's results are indicative. The pilot (50–100 km) gives firm numbers.

---

# 10. Decision support

## 10.1 Treatment rules v0

The maintenance categories come from IRC:82 [Certain]. The rules themselves are [Guessing], for the advisor and CRRI to confirm.

| Situation | Trigger | Treatment | Category | Quantity |
|---|---|---|---|---|
| Any pothole | Potholes > 0% | Pothole repair: hot mix, cold mix or CRRI's ECOFIX | Routine | Pothole area × 1.5, to cut back to square edges [Guessing] |
| Good, isolated cracks | Cracking 1–5% | Crack sealing | Routine or preventive | Crack length |
| Ageing, still above rating 2 | Cracking 5–15% or ravelling 5–10%, IRC rating > 2 | Slurry seal, micro-surfacing or fog seal | Preventive | Section area |
| At the renewal point | IRC rating ≤ 2, or URCI 40–55 | Thin bituminous overlay | Periodic renewal | Section area |
| Poor | URCI < 40, or widespread alligator cracking | **Send for structural testing (FWD, Tier C) before choosing overlay or reconstruction** | Rehabilitation (outside IRC:82) | — |
| Unpaved edge | Above a share of length set with CRRI | Edge or shoulder paving, or verge greening | Dust | Length × width |
| Loose dust on the road | Above an area set with CRRI | More frequent mechanised sweeping; find the source | Dust (operations) | — |
| C&D waste | Present | Removal, and a notice to the owner agency | Dust (enforcement) | Count |
| Broken kerb or footpath | Above a share of length set with CRRI | Kerb or footpath repair | Dust and asset | Length |

## 10.2 Costs

Unit rates come from the CPWD Delhi Schedule of Rates 2023 or the owner agency's own schedule [Likely available]. The advisor picks the item numbers. Each rate is stored as configuration with its source and date. **No invented rates in the demo:** an unconfirmed rate shows as "rate pending".

## 10.3 Prioritisation

For each section with a recommended treatment:

- **Cost** = unit rate × quantity.
- **Benefit** = w_c × URCI gain × traffic weight × length + w_d × DPI reduction × exposure weight × length.
  - The URCI gain per treatment comes from a table [Guessing in v0].
- **Order:**
  1. Must-dos (the safety overrides).
  2. Then the remaining sections by benefit ÷ cost, until the budget runs out.
- **Scenarios:**
  - A budget slider.
  - "Condition only" (w_d = 0) shown next to "condition + dust", with the sections that move between the two lists highlighted.

**Senior-scientist note:** ranking by benefit ÷ cost is a heuristic. Comparing treatment options against each other and planning over several years, as HDM-4 does, needs deterioration models. Those come in Year 2–3. The prototype shows a one-year plan only.

---

# 11. The demo

## 11.1 Screens

1. **Network map:** sections coloured by URCI, IRC band, DPI, owner or data age; filters by owner and road class.
2. **Section page:**
   - A strip of images with detections, blurred.
   - The distress table (% area) and the IRC rating worked through step by step.
   - URCI, ride class, DPI parts, treatment and cost.
   - Scan 1 against Scan 2.
   - Provenance: run, device, model and rule version.
3. **Accuracy page:** the validation results with confidence intervals, a confusion matrix and the failure gallery.
4. **CAQM view:** dust and debris sites from the latest scan, grouped by owner; % of the network Good, Fair and Poor by owner; PM10 background.
5. **Work list:** budget slider, the two rankings side by side, and exports.
6. **Rules:** a scientist can view and edit the YAML, recompute the zone and compare versions.
7. **Review queue:** low-confidence detections to accept or reject.

## 11.2 Twenty-minute script

| Minute | Show | Say |
|---|---|---|
| 0–2 | Network map by owner and road class | "Every 100 m of road around CRRI has a permanent ID and an owner, without km-stones." |
| 2–6 | A poor section: images, distress %, the IRC rating worked through, URCI | "This is your IRC:82 Table 5.3, computed exactly. Here is where the code's weighting hides potholes, and how URCI handles them." |
| 6–9 | Accuracy page | "Here is how well the AI agrees with two engineers, and how well the engineers agree with each other. And here is where it fails." |
| 9–12 | CAQM view and DPI | "These are the sites a flying squad would flag, found from one drive and sorted by agency." |
| 12–16 | Work list and budget slider | "With ₹50 lakh, these sections come first. Add dust to the objective and these move up." |
| 16–18 | Edit a weight in the rules and recompute | "The science is yours. Change the weights and the whole zone recomputes in a minute." |
| 18–20 | Path to the pilot | "The same software runs the 50–100 km pilot with your NSV as the reference." |

## 11.3 Fallbacks

The offline laptop, the screen recording and a printed one-page map of the zone.

---

# 12. Week-by-week plan

Week 0 starts on Monday 7 December 2026. If the start slips, shift every date; the order stays the same. Christmas falls in Week 2 and New Year in Week 3, so Week 3 is planned light.

## Week 0 (7–11 December): decide and set up

- **Choose the zone:**
  - Drive around it.
  - Check Mapillary coverage and image dates.
  - Check that OpenStreetMap is complete there.
  - Get the PWD road list.
- **People:** book the pavement advisor and the second rater now, because holidays are coming. Hire two annotators from 21 December.
- **Equipment:** buy or borrow the camera and mounts; test two phone logging apps; calibrate the camera.
- **Infrastructure:** set up the repo, server, PostGIS, CVAT and ODK Central.
- **Drafts:** the labelling guide and the validation targets.
- **Data:** download the OpenStreetMap snapshot and RDD2022, and start training on RDD2022.
- **Done when:** the zone boundary is agreed, the equipment is calibrated and the infrastructure is running.

## Week 1 (14–18 December): network and Scan 1

- Build links and sections. Seed road class and owner, then check them at a desk.
- Scan 1 (two days), plus the same-day double pass on the 5 km loop.
- Ingest, sync, sample and map-match; check the referencing.
- Run the RDD-trained model on Scan 1 to pick frames for labelling.
- **Gate G1:** at least 95% of 300 checked frames sit on the right link. If not, fix the equipment or the matching and re-drive before any labelling.

## Week 2 (21–24 December): labels and ground truth

- **Labelling sprint:** two annotators and the ML engineer, with the advisor checking.
- **Expert ratings:** 40–60 sections, by two raters working blind, plus the pothole tape measurements.
- **Roadside audit:** desk audit from images, plus the 20% ODK field check.
- **Fix before scoring:** freeze the validation targets and the test-set blocks.
- **Done when:** about 1,500 frames are labelled. The rest finish in Week 3.

## Week 3 (28 December – 1 January): model v1 and indices v0 (light week)

- Finish labelling. Train model v1. Build aggregation, the IRC rating, URCI, DPI v0 and the ride class.
- **Milestone M1, the lean demo:** map, section pages and a simple work list.
- **Gate G2:** section-level agreement on the validation set.
  - If kappa is below 0.4 [Guessing], present the system as "AI-assisted screening with human review".
  - In that case, spend Week 4 on the review workflow.

## Week 4 (4–8 January): Scan 2 and validation

- **Scan 2:** process it with the frozen model v1. Compute repeatability and stability.
- **Testing:** score the test set once. Run the pothole size check.
- **Optional:** silt sampling (about 12 samples) sent to the lab.
- **Rules and costs:** the treatment rules and unit rates with the advisor.

## Week 5 (11–15 January): decision support and the app

- Prioritisation, budget scenarios, the CAQM view, the rules editor, exports and the review queue.
- First draft of the validation report.

## Week 6 (18–22 January): hardening and demo

- Rebuild everything from raw data, to prove it is reproducible. Make the offline laptop copy and the screen recording.
- Two rehearsals, with outsiders playing the CRRI scientist; fix what they find.
- Final outputs: a two-page summary, the validation report and the demo.
- **Milestone M2: full prototype ready to demo, Friday 22 January 2027.**

---

# 13. Team and cost

## 13.1 Roles

| Role | Who | Time | Owns |
|---|---|---|---|
| Tech lead (backend, GIS, data) | Mulamatics | Full-time, 6 weeks | Referencing, pipeline, database, API, deployment, demo |
| ML and vision engineer | Mulamatics | Full-time, 6 weeks | Camera calibration, labels, models, ground projection, evaluation |
| Frontend engineer (optional) | Mulamatics | Half-time, Weeks 3–6 | Web app. Without one, the tech lead builds a simpler interface |
| Pavement advisor | Retired PWD or CRRI engineer, or an academic | About 8 days | Labelling guide, ratings, treatment rules, rates, review |
| Second rater | A CRRI scientist (ask) or another engineer | 2–3 days | Independent ratings |
| Annotators | 2 interns (civil engineering or computer science) | 2–3 weeks | Labels and desk audit |
| Driver | Hired with the car, or a team member | 4–5 days | Scans |

## 13.2 Cash costs for the full prototype

All figures are [Guessing]; check prices before spending.

| Item | Basis | ₹ |
|---|---|---|
| Pavement advisor | 8 days at ₹5–8k | 40–64k |
| Second rater | 3 days at ₹4–6k (₹0 if from CRRI) | 0–18k |
| Annotators | 2 people, about 3 weeks of stipend | 22–35k |
| Camera and mounts | GoPro HERO13 Black and mounts (₹0 if borrowed) | 0–50k |
| Car with driver (BS-VI or CNG), and fuel | 5 days | 12–20k |
| GPU rental | 30–60 hours at ₹60–180 per hour | 2–11k |
| Server and storage in India | 2 months | 10–20k |
| Field kit | Checkerboard, tape, measuring wheel, cones, vests | 5–8k |
| Silt sampling (optional) | Vacuum, plus 12 lab sieve tests | 0–30k |
| Contingency | About 10% | 10–25k |
| **Cash total** | | **₹1.0–2.8 lakh** |

**Team time:**

- **Full prototype:** 3–3.5 person-months, or about ₹3–5.25 lakh at the assumed rate. **All-in cost: about ₹4–8 lakh.**
- **Lean demo:** about 1.5 person-months plus ₹0.25–1.05 lakh cash. **All-in cost: about ₹1.75–3.3 lakh.**

---

# 14. Risks

| Risk | Likelihood | Mitigation | Early warning |
|---|---|---|---|
| AI accuracy below target (India is the hardest country: best F1 0.58) | High | Judge at section level, use the review queue, present as screening, and show the human-to-human ceiling | Validation kappa in Week 3 |
| Winter fog, low sun and shadows | High | Scan 11:00–15:00, add shadow examples to training, log the weather | Week 1 frames |
| GPS errors under flyovers and between tall buildings | Medium | Confidence flags; flagged sections left out of validation | Gate G1 |
| Pothole size errors from road camber, slope and braking tilt | Medium | Near zone only, tilt correction, tape check | Week 2 tape check |
| Advisor or rater unavailable over the holidays | Medium | Book in Week 0; keep an academic as backup | Week 0 |
| Licence problems (Mapillary, RDD2022, IDD) | Medium | Licence register (Section 3.5); retrain on our own data before any sale | Ongoing |
| Police or residents question the filming | Low | Authorisation letter, blurring, no stopping to film people | — |
| GRAP stage changes | Medium | BS-VI or CNG car | Daily AQI |
| Scope creep | High | The out-of-scope list (Section 4.2); the tech lead says no | Weekly review |
| Demo-day failure | Medium | Offline laptop and screen recording | Week 6 rehearsals |
| CRRI already has a RAMS vendor | Unknown | The Tier A pipeline, DPI and CAQM view still sell as add-ons | First meeting |
| ODbL obligations on the derived road network | Medium | Keep the OpenStreetMap-derived layer separate; legal check before the pilot | Before the pilot |

---

# 15. What carries into the pilot

| Kept for the pilot | Thrown away |
|---|---|
| Referencing model and database schema | Zone-specific manual edits (some are kept) |
| Processing pipeline, calibration procedure and run sheets | The demo script and demo user accounts |
| Labelled NCR images, the labelling guide, the models and the evaluation harness | Any rate not taken from an official schedule |
| The index and rules engine with its configuration files | |
| The web app shell, exports and review queue | |
| The validation method and report template | |

---

# 16. Requests to CRRI and open items

## 16.1 What to ask CRRI for

All of these are optional; the prototype stands without them.

1. One scientist for 2–3 days as the second rater.
2. A Roughometer-III run over about 10 km of our zone, to calibrate the ride class.
3. A sample NSV export from any project, to build the first import adapter.
4. Silt loading data from the 2025 NEERI–CRRI road-dust study.
5. Two hours each to review the labelling guide and the treatment rules.
6. Confirmation of what IRC:82-2023 changed in Table 5.3 and Appendix 4.

## 16.2 Open items to verify

1. IRC:82-2023 text. We worked from the 2015 edition.
2. RDD2022 data licence.
3. Mapillary's commercial terms (Section 12 of its terms) and its coverage in Zone A.
4. IDD licence, for any commercial use.
5. CPWD DSR 2023 item numbers and rates: pothole repair, crack sealing, micro-surfacing, bituminous overlay, kerb, paver blocks.
6. Who maintains Delhi roads under 60 feet of right of way.
7. The CAQM Detailed Guidance Document (dated 7 January 2025 per one report), especially its RAMS section.
8. GoPro HERO13 Black price in India, and its GPS sample rate.
9. Current E2E Networks GPU prices.
10. WorldPop and ESA WorldCover licences.
11. The conversion between the Indian bump integrator reading and IRI in IRC:SP:16-2019.
12. The distance from Zone A to the Okhla Phase-2 station, and whether OpenAQ carries it.

---

# Sources

**Codes and science**

- IRC:82-2015, Code of Practice for Maintenance of Bituminous Road Surface (Tables 5.1–5.5, Section 7, Appendix 4): https://law.resource.org/pub/in/bis/irc/irc.gov.in.082.2015.pdf
- US EPA AP-42 Section 13.2.1, Paved Roads (January 2011): https://www.epa.gov/sites/production/files/2020-10/documents/13.2.1_paved_roads.pdf
- Alshetty et al., silt load on Delhi roads (deposition by traffic density): https://www.wctrs-society.com/wp-content/uploads/abstracts/mumbai/WCTR2019_Mumbai_993.pdf
- Alshetty and Shiva Nagendra, silt load near construction sites in Delhi and Chennai: https://link.springer.com/10.1007/s11869-021-01102-x
- CSIR-NEERI and CSIR-CRRI, road dust resuspension report (February 2025; found, not read): https://caqm.nic.in/WriteReadData/LINKS/CSIR%20NEERI%20Final-Report-Road%20Dustf9a2b8b5-29d4-42a0-ac58-c6e0371020bd.pdf
- Smartphone roughness evaluation in an urban area (UCL): https://www.ucl.ac.uk/bartlett/construction/sites/bartlett_construction/files/evaluating_smartphone-based_road_roughness_estimation_systems_in_an_urban_area.pdf
- Smartphone roughness study reporting R² = 0.72: https://link.springer.com/10.1007/s42947-021-00069-3
- Multi-modal roughness preprint (RoadLab Pro is closed): https://arxiv.org/abs/2606.03427
- Pothole area from a single video camera: https://arxiv.org/abs/2505.21049 and https://isprs-annals.copernicus.org/articles/X-4-W7-2025/75/2025/isprs-annals-X-4-W7-2025-75-2025.pdf

**Datasets and AI**

- RDD2022 dataset paper (India counts, classes, resolution): https://arxiv.org/abs/2209.08538
- CRDDC 2022 challenge paper (per-country F1 scores): https://arxiv.org/abs/2211.11362
- RDD2022 on Figshare: https://figshare.com/articles/dataset/RDD2022_-_The_multi-national_Road_Damage_Dataset_released_through_CRDDC_2022/21431547
- RDD2022 code repository: https://github.com/sekilab/RoadDamageDetector
- iWatchRoad, dashcam pothole detection in India: https://arxiv.org/html/2508.10945v2
- India Driving Dataset: https://inai.iiit.ac.in/domains/idd.html
- RF-DETR licensing: https://roboflow.com/model-licenses/rf-detr and https://github.com/roboflow/rf-detr
- Ultralytics licence: https://www.ultralytics.com/license
- EgoBlur: https://huggingface.co/projectaria/EgoBlur

**Software (licences checked through GitHub on 7 December 2026)**

- Valhalla: https://github.com/valhalla/valhalla and Meili: https://valhalla.github.io/valhalla/meili/overview
- FMM: https://github.com/cyang-kth/fmm
- Martin: https://github.com/maplibre/martin
- MapLibre GL JS: https://github.com/maplibre/maplibre-gl-js
- ODK Central: https://github.com/getodk/central
- CVAT: https://github.com/cvat-ai/cvat
- GoPro GPMF parser: https://github.com/gopro/gpmf-parser
- GoPro HERO13 Black: https://gopro.com/en/na/shop/cameras/buy/hero13black/CHDHX-131-master.html

**Open data and air quality**

- Mapillary licences: https://help.mapillary.com/hc/en-us/articles/115001770409-Licenses
- Mapillary terms: https://mapillary.com/legal
- Overture Maps attribution and licences: https://docs.overturemaps.org/attribution
- OpenAQ API quick start: https://docs.openaq.org/using-the-api/quick-start
- OpenAQ API keys: https://docs.openaq.org/using-the-api/api-key
- CPCB NCR air quality bulletin listing DPCC stations, including Okhla Phase-2: https://cpcb.nic.in/uploads/AQM/AQ-NCR-25022025.pdf

**CAQM, rules and ownership**

- CAQM-CRRI-SPA tripartite MoU (June 2025): https://caqm.nic.in/WriteReadData/LINKS/CAQM%20PR%201006202503f374d5-eb01-4d11-9e22-a0bcf1393023.pdf
- State MoUs and the guidance document date: https://www.devdiscourse.com/article/science-environment/3815997-ncr-states-sign-mous-to-tackle-road-dust-cut-pm10-levels
- CAQM special drive on road dust, October 2026: https://newsonair.gov.in/caqm-conducts-special-drive-to-assess-road-dust-cleaning-operations-in-delhi/
- Daily Pioneer, 17 violations on Ring Road: https://dailypioneer.com/delhi/caqm-flags-17-dust-violations-on-ring-road
- CAQM inspection of 321 road stretches: https://www.newsonair.gov.in/caqm-inspects-321-delhi-road-stretches-to-monitor-dust-mitigation-measures/
- CAQM considers road dust sensors: https://www.tribuneindia.com/news/delhi/amid-rising-pollution-caqm-mulls-dust-sensors-on-delhi-ncr-roads
- Geospatial guidelines 2021 (DST): https://dst.gov.in/sites/default/files/Final%20Approved%20Guidelines%20on%20Geospatial%20Data.pdf
- Street-view surveys only by Indian entities: https://www.devdiscourse.com/article/law-order/1992524-terrestrial-mobile-mapping-survey-street-view-survey-only-by-indian-entities-govt
- DPDP Rules 2025 (PIB): https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/nov/doc20251117695301.pdf
- DPDP rollout timeline: https://yourstory.com/2025/11/digital-personal-data-protection-dpdp-rules-2025-rollout-over-18-months
- GRAP Stage III rules (November 2026): https://www.businesstoday.in/india/story/grap-3-curbs-revoked-in-delhi-will-restrictions-on-bs-3-petrol-bs-4-diesel-cars-to-continue-what-we-know-568060-2026-11-18
- Revised GRAP schedule (September 2026): https://newsonair.gov.in/caqm-approves-revised-grap-schedule-for-national-capital-region/
- PWD Delhi road records (example page): https://pwddelhi.gov.in/Home/RoadCSR?Rid=559
- IDR, Delhi governance report (PWD maintains roads above 60 feet): https://idronline.org/wp-content/uploads/2025/01/Governance-Breakdown.pdf
- E2E Networks GPU pricing: https://www.e2enetworks.com/gpus/nvidia-h100.md and https://e2enetworks.com/cloud-terms/gpu/gpu-rental-india

---

# Appendix A. Database schema (core tables)

```sql
-- Reference network (metric CRS: UTM 43N)
CREATE TABLE agency (
  agency_id text PRIMARY KEY,
  name      text NOT NULL
);

CREATE TABLE link (
  link_id          text PRIMARY KEY,           -- our ID, never an OSM ID
  road_name        text,
  road_class       text,                       -- IRC:86 urban class
  oneway           boolean,
  owner_agency     text REFERENCES agency,
  owner_source     text,                       -- rule / agency list / manual
  owner_confidence real,
  row_width_m      real,
  lanes            smallint,
  pavement_type    text,                       -- bituminous / rigid / unknown
  osm_way_ids      bigint[],                   -- crosswalk only
  osm_snapshot     date,
  geom             geometry(LineString, 32643) NOT NULL
);

CREATE TABLE section (
  section_id text PRIMARY KEY,                 -- link_id + sequence
  link_id    text REFERENCES link,
  seq        int,
  m_from     real,
  m_to       real,
  geom       geometry(LineString, 32643) NOT NULL
);

-- Surveys and observations
CREATE TABLE survey_run (
  run_id         uuid PRIMARY KEY,
  device_id      text,
  vehicle        text,
  operator       text,
  started_utc    timestamptz,
  ended_utc      timestamptz,
  weather        text,
  calibration_id text,
  notes          text
);

CREATE TABLE frame (
  frame_id    uuid PRIMARY KEY,
  run_id      uuid REFERENCES survey_run,
  t_utc       timestamptz,
  geom        geometry(Point, 32643),
  heading_deg real,
  speed_kmh   real,
  link_id     text,
  m           real,
  match_conf  real,
  image_uri   text,
  blurred     boolean
);

CREATE TABLE detection (
  det_id        uuid PRIMARY KEY,
  frame_id      uuid REFERENCES frame,
  model_version text,
  class         text,
  score         real,
  footprint     geometry(Polygon, 32643)       -- projected onto the road
);

CREATE TABLE defect (                           -- de-duplicated across frames
  defect_id     uuid PRIMARY KEY,
  run_id        uuid REFERENCES survey_run,
  class         text,
  link_id       text,
  m_from        real,
  m_to          real,
  area_m2       real,
  n_views       int,
  conf          real,
  review_status text,                          -- auto / accepted / rejected
  geom          geometry(Polygon, 32643)
);

CREATE TABLE ride_obs (
  run_id     uuid,
  section_id text,
  metric     text,
  value      real,
  speed_kmh  real,
  n_samples  int
);

-- Versioned science and results
CREATE TABLE config_version (
  config_hash text PRIMARY KEY,
  yaml        text,
  author      text,
  created_at  timestamptz,
  note        text
);

CREATE TABLE section_result (
  section_id     text,
  run_id         uuid,
  config_hash    text REFERENCES config_version,
  coverage       real,
  distress       jsonb,                        -- % area per class
  irc_rating     real,
  irc_band       text,
  urci           real,
  urci_band      text,
  ride_class     smallint,
  dpi            real,
  dpi_components jsonb,
  treatment      text,
  quantity       real,
  cost_inr       numeric,
  priority_rank  int,
  computed_at    timestamptz,
  PRIMARY KEY (section_id, run_id, config_hash)
);
```

# Appendix B. Example rules file (v0, to be replaced by CRRI)

```yaml
version: rules-v0.1
status: "Mulamatics draft. All URCI and DPI numbers are guesses for CRRI to replace."

irc82:
  edition: "IRC:82-2015"
  table: "5.3 urban roads"
  ranges:            # % of section area; rut depth in mm
    cracking:   {good: "<5",  fair: "5-15",       poor: ">15"}
    ravelling:  {good: "<5",  fair: "5-10",       poor: ">10"}
    potholes:   {good: "=0",  fair: ">0 to 0.5",  poor: ">0.5"}
    settlement: {good: "<1",  fair: "1-5",        poor: ">5"}
    rut_mm:     {good: "<5",  fair: "5-10",       poor: ">10"}
  appendix4_weights:
    cracking: 1.0
    ravelling: 0.75
    potholes: 0.5
    settlement: 0.75
    rut_mm: 1.0

urci:
  deduct_curves:     # [extent %, deduct]; straight lines between points
    cracking:   [[0, 0], [5, 30], [15, 60], [40, 75]]
    ravelling:  [[0, 0], [5, 30], [10, 60], [30, 75]]
    potholes:   [[0, 0], [0.01, 30], [0.5, 60], [3, 90]]
    patching:   [[0, 0], [10, 20], [30, 40]]
    edge_break: [[0, 0], [5, 20], [20, 40]]   # % of section length
  combine: {largest: 1.0, second: 0.5, rest: 0.25}
  bands: {good_min: 70, fair_min: 40}
  must_do:
    potholes_pct_above: 0.5
    road_classes: [arterial, sub_arterial]

dpi:
  silt_proxy_weights:
    dust_deposit: 0.35
    unpaved_edge: 0.25
    cd_waste: 0.15
    kerb_footpath_gap: 0.15
    edge_break: 0.10
    vegetation_credit: -0.10
  traffic_per_day_default:   # replace with counts
    arterial: 40000
    sub_arterial: 20000
    collector: 8000
    local: 2000
  weight_index:              # relative, not tons
    local: 1.0
    collector: 1.2
    sub_arterial: 1.4
    arterial: 1.6
    industrial_multiplier: 1.5
  weight_exponent: 1.02      # AP-42
  silt_calibration: null     # f(S) = S until silt samples exist
```

# Appendix C. Labelling classes

| Class | Shape | IRC:82-2015 reference | Common look-alikes |
|---|---|---|---|
| Pothole | Polygon | 7.5 Disintegration | Manholes, dark patches, water, deep shadows |
| Alligator crack | Polygon | 7.3.3 | Tree-shadow patterns, rough patches |
| Linear crack | Box per crack segment | 7.3.4, 7.3.5 | Joints, lane markings, sealed cracks, tyre marks |
| Patch | Polygon | Table 5.1 "patching" | New overlay edges, oil stains |
| Edge break | Polygon | 7.5 Edge breaking | Unpaved edge (labelled separately) |
| Loose dust or sand | Polygon | (CAQM "visible road dust") | Faded or worn surface, dry patches |
| C&D waste or debris | Polygon | (CAQM "C&D waste") | Parked material, kerb stones |
| Manhole or cover | Box | (point asset) | Potholes, patches |
| Speed breaker | Box | (point asset) | Patches, road markings |

**Surface segmentation:** paved road, unpaved soil, footpath, vegetation, other.

# Appendix D. Code layout

```
rams-prototype/
  infra/          docker-compose.yml, environment templates, backups
  db/migrations/  SQL migrations (Appendix A)
  configs/        rules-*.yaml, treatments-*.yaml, rates-*.yaml
  network/        OSM build scripts, road-class and owner mapping tables
  pipeline/       ingest/ sync/ blur/ mapmatch/ detect/ project/
                  aggregate/ indices/ decide/
  ml/             training configs, evaluation harness, frozen test-set list
  api/            FastAPI app
  web/            React + MapLibre app
  field/          ODK XLSForms, run sheet, calibration procedure
  docs/           labelling guide, validation protocol, licence register,
                  compliance notes
  tests/          unit, golden (IRC:82 Appendix 4 example), 1 km end-to-end
  Makefile        make ingest RUN=..., make rebuild, make eval, make demo-offline
```

# Appendix E. Run sheet (one per run)

| Field | Example |
|---|---|
| Run ID and date | auto, 15-12-2026 |
| Crew | driver, operator |
| Vehicle and fuel type | registration number, BS-VI or CNG |
| Camera and calibration ID | HERO13 #1, cal-2026-12-11 |
| Phone and logging app | model, app, sample rate |
| Start and end UTC; route file | 05:40–09:20 UTC, zoneA_loop1.gpx |
| Weather and light | sunny, haze, dry road |
| Clock-sync clip filmed | yes / no |
| Events | stopped behind bus at junction X; road closed at Y |
| Files and checksums | auto at ingest |
