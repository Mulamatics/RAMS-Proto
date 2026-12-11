---
title: "RAMS Open-Data Prototype: Complete Build Plan"
subtitle: "A five-week plan to build an online Road Asset Management prototype for Delhi using only open data, with no field work"
author: "Mulamatics"
date: "8 December 2026 (working draft; AI model sections revised 11 December 2026)"
---

# How to read this

This plan is the open-data version of `rams_prototype_plan.md`. That plan sends a camera car around CRRI. This one needs no travel to NCR: every input is open data or desk work, and the result is shown online.

What stays the same as the field plan:

- **Shared parts:** the database, the 100 m sections, the rules file and the indices.
- **The method:** targets are fixed before results are scored, and every number carries a label.

Anything built here carries over to the field pilot.

Two experts were kept in mind while writing:

- **A senior software engineer** asks: can it be built in five weeks, will it stay up during the demo, and what does it cost to run?
- **A senior pavement and air-quality scientist** asks: what does this actually measure, how do you know it is right, and what are you not allowed to claim?

Every claim carries a label:

| Label | Meaning |
|---|---|
| [Certain] | Read in a primary source, or checked by us |
| [Likely] | From a reliable secondary source, or strongly implied |
| [Guessing] | Our estimate or judgement; check before relying on it |

---

# 1. Summary

## 1.1 What we build

A private web app, opened by link, showing **40 to 80 km of Delhi roads** cut into 100 m sections. Every input is open data. For each section it shows:

- **Visible distress:** potholes, cracks, ravelling and patches, found by AI in open street-level images (Mapillary). Every section shows the **date of the images** it is based on.
- **Indices:** the **IRC:82 condition rating**, computed on the defects a camera can see, and our own 0–100 **URCI** score.
- **Dust:** a **dust-risk ranking** that combines visible dust and debris with open land-cover, road class and air-quality data.
- **Assets:** an inventory of traffic signs, street lights and manholes, taken from Mapillary's own free detections.
- **Decisions:** a **recommended treatment and cost**, a **ranked work list** and a **budget slider**.
- **Method Lab:** a page showing how accurate the AI is and how it was tested. That page is what a scientist will look at first.

It is shown live over a video call, with a recorded backup video and an offline copy on a laptop.

## 1.2 The five claims we will make

1. **No vehicle needed for a first look.** Any Indian city with open street imagery can get a first condition map of its covered roads in days, with no vehicle.
2. **Measured accuracy.** The AI finds visible road damage on Indian roads, and we state how accurate it is. We test it on a public benchmark and against blind ratings by pavement experts who look at the same images.
3. **Transparent indices.** The IRC:82 rating and URCI come from a versioned rules file, so anyone can trace and repeat each number.
4. **Dust ranking that can be tested.** The dust-risk ranking can be checked against CAQM's own inspection findings.
5. **Ready for CRRI's data.** The same software takes CRRI's survey vehicle (NSV) data in the pilot. An import stub is part of the prototype.

## 1.3 What we will not claim

- Roughness (IRI), rut depth or structural strength. These cannot be seen in ordinary images.
- Current condition where images are old. Each section shows the image date and a freshness grade.
- Real PM10 emissions in grams. The dust score is a ranking, not an emission figure.
- That the results are checked on site. They are checked against images. Site checks come from the optional home-city track (Section 9.4) or from CRRI's survey-vehicle data in the pilot.

## 1.4 Time and cost

| Version | Time | Cash | All-in (with team time) |
|---|---|---|---|
| Lean online demo (Milestone M1) | 2.5 weeks | ₹0.3–0.6 lakh | about ₹1.5–2.4 lakh |
| Full online prototype (Milestone M2) | 5 weeks + holiday slack | ₹0.65–1.5 lakh | about ₹3.4–5.6 lakh |
| Optional home-city field track | 2 days inside the 5 weeks | + ₹8–16k | small |

All figures are [Guessing], at an assumed ₹1–1.5 lakh per person-month. The field plan's all-in cost was ₹4–8 lakh. The saving is mostly the car, the camera, the drives and the field days.

If work starts on Wednesday 9 December 2026, the full prototype can be shown on **Friday 15 January 2027**.

## 1.5 Key decisions

| Decision | Choice | Why |
|---|---|---|
| Street images | Mapillary only | Its terms allow AI training and client services. Google Street View is out: its platform terms ban using its content to train or test AI [Likely] |
| Zone | Picked by a coverage check in Week 0. The starting candidate is central New Delhi plus the best-covered south Delhi corridors | The area around CRRI on Mathura Road has almost no open imagery [Certain, checked 8 Dec 2026] |
| AI model | Two models, both trained on our own Delhi labels. **Model A, RF-DETR segmentation** (Apache-2.0), finds objects: potholes, patches, debris, edge breaks. **Model B, a DINOv2-based area model** (EoMT, MIT, on an Apache-2.0 backbone), marks areas: the carriageway, cracked area, ravelling, dust, vegetation. RDD2022 India is used only in a separate research lineage until its licence is confirmed | Avoids the AGPL licence of Ultralytics YOLO. IRC:82 scores the **area of pavement affected**, and RF-DETR cannot mark areas such as the road itself, which is the denominator of every %. Section 3.13 |
| Serving | Results computed in batches and published as static map tiles and files; a small API only for the expert portal | A static site cannot crash during a demo and costs almost nothing to run |
| Images in the app | Never stored or re-hosted by us; shown through Mapillary's own viewer, with attribution | Keeps within Mapillary's terms (Section 3.2) |
| Ground truth | Blind expert ratings of the same images, done remotely; optional field truth in the home city; CRRI survey-vehicle data in the pilot | The only honest options without travelling to NCR |
| How results are shown | As "visual screening, dated" | Matches what the data can support |

---

# 2. What open data can and cannot do

This is the senior scientist's view, set out before any building starts.

| Question an engineer asks | Can open data answer it? | Notes |
|---|---|---|
| Where are the roads, and what class are they? | **Yes** | OpenStreetMap and Overture |
| Which agency owns each road? | **Partly** | Rules of thumb (PWD Delhi keeps roads of 60 ft right of way and above [Likely]) plus OSM tags. Must be marked "unverified" |
| What does the surface look like? | **Partly** | Only where Mapillary has images, only as of the capture date, and only the part of the road the camera saw |
| How large are the potholes and cracked areas? | **Roughly** | From one uncalibrated camera, area has wide error. We report bands, not exact numbers |
| How rough is the ride (IRI)? | **No** | Needs vehicle sensors. Out of scope |
| Rut depth, settlement, deflection? | **No** | Needs lasers, levels or a deflectometer (FWD) |
| How much dust is on the road (silt loading)? | **No** | Needs vacuum sampling. Literature values give priors only |
| Is dust or debris visible? | **Yes, as a picture** | This is the same visual check CAQM flying squads use |
| Which roads did inspectors flag for dust? | **Partly** | CAQM press releases name some flagged stretches |
| Is there exposed soil nearby? | **Roughly** | Satellite land cover at 10 m |
| What is the air quality nearby? | **Yes, as context** | CPCB stations. A station's PM10 cannot be blamed on one road |
| How much traffic? | **No** | No open counts for Delhi. Road class is used as a stand-in |
| What would repairs cost? | **Yes, illustrative** | Delhi Schedule of Rates (DSR) |

**Main conclusion:** open data supports a **visual screening tool** that is honest about dates and coverage. It cannot replace a measured survey.

The pitch to CRRI therefore cannot be "we replace your survey". It is: **"we show the full decision chain working today on open data, and it is ready to run on your survey-vehicle data."**

**Sampling bias to state up front:**

- Open imagery is concentrated on the main roads of central New Delhi.
- Those roads are among the best kept in the city [Likely].
- So the demo will show fewer defects than a typical Delhi zone. We will say so, and we will add the worst-condition corridors we can find with coverage.

---

# 3. Research findings

## 3.1 Open imagery coverage in Delhi

We viewed Mapillary's public coverage map on 8 December 2026. The figures below are screenshots of it [Certain for what the map showed on that date].

- **Central New Delhi (the Lutyens' area)** has dense coverage on almost every main road and roundabout. This covers Kartavya Path, Janpath, Lodhi Road and the roads around India Gate.
- **South Delhi** has scattered lines: Lajpat Nagar, Greater Kailash, Chirag Delhi, Kalkaji and Vasant Vihar.
- **Noida** has a few corridors.
- **Around CSIR-CRRI**, along Mathura Road, Okhla and Jasola, there is almost nothing. That rules out a zone around CRRI's own campus.
- **The capture dates of the imagery were not checked.** The map's colour-by-age filter did not respond to us. Checking dates is the first task in Week 0 (Gate G0).

![Mapillary coverage over south and central Delhi, 8 December 2026 (screenshot of mapillary.com; © Mapillary and its map data providers). Green lines are roads with images.](figures/mapillary_delhi_2026-12-08.png){ width=95% }

![Central New Delhi: dense coverage on most main roads (screenshot, 8 December 2026).](figures/mapillary_central_delhi_2026-12-08.png){ width=95% }

![Around CSIR-CRRI on Mathura Road and Okhla: almost no coverage (screenshot, 8 December 2026).](figures/mapillary_crri_area_2026-12-08.png){ width=95% }

Other sources of street images:

| Source | Result | Label |
|---|---|---|
| Panoramax | No images near CRRI | [Certain] |
| KartaView | Our API check returned nothing, even for a test city, so the result is inconclusive | [Certain] |
| Google Street View | Covers Delhi through Indian partners, but Google Maps Platform terms ban using its content to train, test or validate AI models | [Likely] |

## 3.2 Mapillary's terms (effective 15 February 2024)

We read the terms in full [Certain for the text; our reading of what it means legally is [Guessing]].

**What the terms say:**

- **Imagery licence:** other users' images are under CC BY-SA, "unless we indicate otherwise".
- **Commercial use (Section 12):** allowed for "improvement, training, and development of products" (the list also covers services, maps, algorithms, datasets and technologies) and "in the provision of services for or on behalf of one or more of your clients". The user must keep "technical safeguards" against re-identifying or unblurring people, and business processes against accidental disclosure.
- **Restrictions (Section 5):** no copying or public display beyond what is permitted, no "derivative works based upon the Mapillary Services", no data mining or robots not approved by Mapillary, and no use for automatic vehicle control.
- **Developer terms (Section 11):** the app must be registered, must "materially supplement" Mapillary and must not "merely redistribute Content". Extracted data needs the Mapillary logo and a link back.
- **Licence of Mapillary's own detections:** no separate licence is stated for map features or detections.

**Design rules that follow:**

1. Register an app and use the official API.
2. Never store or serve original images from our own servers. Show them through MapillaryJS or the API's thumbnail links.
3. Store only image IDs, metadata and our own derived detections.
4. Show the Mapillary logo and a link on every map and image view.
5. Never try to unblur faces or number plates.
6. **Write to Mapillary in Week 0** to confirm that a road-condition service for public agencies fits Section 12. Until it is confirmed, keep the demo private, as an evaluation.

## 3.3 The Mapillary API

The image record includes the fields we need [Certain]:

| Field | Use |
|---|---|
| `captured_at` | Capture date and freshness |
| `camera_type` (perspective, fisheye, equirectangular, spherical), `is_pano` | Choosing frames, handling 360° images |
| `camera_parameters` (focal, k1, k2) | Correcting lens distortion |
| `computed_geometry`, `computed_compass_angle`, `computed_rotation`, `computed_altitude` | Position and direction after Mapillary's own 3D reconstruction (SfM) |
| `sfm_cluster`, `mesh` | 3D points, which may allow a metric ground plane |
| `quality_score` (0–1, may be empty) | Filtering out poor images |
| `sequence`, `make`, `model` | Splitting data without leakage, checking camera consistency |
| `thumb_256_url` to `thumb_2048_url`, `thumb_original_url` | Inference |
| `detections` | Mapillary's own object detections |

**Search limits:**

- **Bounding box searches** [Certain]: the box must be under 0.01 square degrees, and up to 5,000 results come back per call.
- **Rate limits** [Likely; from an extracted summary of the docs]:
  - entity calls: 60,000 per minute per app;
  - search calls: 10,000 per minute;
  - tiles: 50,000 per day.

That is more than a 100 km zone needs.

## 3.4 Mapillary's free map features

- Mapillary publishes **42 point-feature classes and over 1,500 traffic-sign classes** as map features [Likely]. These include street lights, manholes, fire hydrants, benches and signs.
- That gives a **road asset inventory without training any model**.
- No pothole class is exposed [Likely; from a forum thread], so all distress detection is ours.

## 3.5 AI training data

| Dataset | What it gives | Licence | Label |
|---|---|---|---|
| RDD2022 India subset | 9,665 images from Delhi, Gurugram and Haryana at 960×720. Labels: potholes 3,187, alligator cracks 2,021, longitudinal cracks 1,555, transverse cracks 68. **Boxes only** | The sources conflict. Figshare's licence field is **blank**; the GitHub README says CC BY-SA 4.0; but the paper says the India images are the RDD2020 data, published on Mendeley under **CC BY-NC 3.0** (non-commercial). Figshare says road agencies may use the data and models trained on it. **Email the authors** | [Certain] that the sources conflict (checked 11 Dec 2026) |
| RDD2020 India | 7,706 smartphone images at 720×720 | Mendeley: CC BY-NC 3.0 | [Certain] (checked 11 Dec 2026) |
| BharatPotHole (iWatchRoad, NISER) | Over 7,000 dashcam frames, Odisha | Unknown | [Likely] |
| Indian bus smartphone data (Kolkata, Bhubaneswar, Durgapur, 2017) | Accelerometer and GPS, with pothole and speed-breaker events | Mendeley (check) | [Likely]. Not used: no ride module |

**Benchmark to beat:** the best entry in CRDDC 2022 reached F1 0.583 on India, against 0.770 across all countries [Certain]. India is the hardest country in that benchmark.

**Leakage warning:** RDD images have no location. Splitting them at random puts near-duplicate frames on both sides, so the score comes out too high. Our main accuracy number will therefore come from **Delhi images split by sequence and by area**. RDD numbers are a sanity check only.

**No clean public pixel labels:** every public pavement dataset with pixel masks (CRACK500, CrackForest, DeepCrack, GAPs, CrackSeg9k, Pothole-600) is non-commercial or has no licence at all, and most are top-down crops. Road-scene datasets with road-surface pixels (Cityscapes, ADE20K, the Mapillary Vistas research edition) are non-commercial too. **Our own Delhi masks are the only clean pixel labels** [Certain, checked 11 Dec 2026].

## 3.6 Road dust science

- **The US EPA AP-42 method (13.2.1)** gives E = k(sL)^0.91 (W)^1.02, with k = 0.62 g per vehicle-km for PM10 [Certain].
  - sL is silt loading in g/m²; W is mean vehicle weight.
  - Emissions rise almost in step with silt loading and vehicle weight.
- **Delhi measurements:**
  - Dust deposition of about **3, 25 and 44 g/m² per day** on low-, medium- and high-density roads, from a CSIR-CRRI study [Likely].
  - About **40 g/m² per day** near construction sites [Likely].
  - A secondary source cites an average silt loading of **14.47 g/m²** from the February 2025 CSIR-NEERI and CSIR-CRRI report [Likely].
- **Visible dust and C&D waste** are the categories CAQM's flying squads record during inspections [Certain].
- **CAQM's 2026 Delhi drives** name some flagged stretches:
  - **April 2026:** 34 violations, including Mahakavi Goswami Tulsidas Marg, Keshopur Road, Najafgarh Road and Vedic Marg.
  - **October 2026:** 17 violations along 35 km of the Inner and Outer Ring Road (PWD roads).
  - **December 2025:** drives covered 79 stretches, and another 136 DDA stretches [Likely].

## 3.7 Satellite land cover

- **Dynamic World** gives a 10 m land cover every 2–5 days, with a probability for "bare ground" [Certain].
- Bare ground is often confused with built-up land, so a confidence threshold is needed [Likely].
- **Licensing:**
  - Dynamic World data is under CC BY 4.0 [Likely].
  - Using Google Earth Engine for commercial work needs a paid licence [Likely].
- **Our choice:** compute a bare-soil index directly from **Sentinel-2 L2A** images. These are free under the Copernicus licence and available as open cloud files (e.g. Earth Search on AWS). Add **ESA WorldCover 10 m** (CC BY 4.0) as a stable base layer. This avoids the Earth Engine licence question.

## 3.8 Air quality data

- **CPCB station data** is on data.gov.in, which says it uses the Government Open Data Licence. That claim comes from a forum source [Likely].
- **OpenAQ** needs a free registration for its API, and the licence varies by source [Certain].
- **Stations in and near central Delhi** include Mandir Marg, Major Dhyan Chand National Stadium and Lodhi Road [Likely].
- **How we use it:** context only, shown as station dots with recent PM10 and PM2.5. Linking one road to one station's reading would be bad science.

## 3.9 What agencies publish

- **Pothole counts:** PWD Delhi identified **14,757 potholes on its roads between 1 January and 4 June 2026**, and repaired 12,762 [Likely]. These are totals only, with no map.
- **Complaints:** the PWD Sewa portal publishes monthly complaint counts [Certain].
- **Planned mapping app:** a PWD road-asset mapping application has been announced [Likely].
- **For this prototype:** none of this is usable per section. It serves as context in the pitch.

## 3.10 CRRI's own survey vehicle

- **What CRRI is doing:** it began surveying Delhi roads with its own Network Survey Vehicle around **3 August 2026**, with PWD Delhi, under the CAQM framework [Likely; the date is from a news timestamp].
- **What the vehicle carries:** laser profiling, high-resolution cameras, GNSS and automatic distress mapping [Likely].
- **What this means for us:** CRRI already has, or is collecting, measured data for Delhi. The prototype must present itself as a **complement**: the decision layer, cheap frequent monitoring between surveys, and coverage of streets the vehicle does not run. **The NSV import adapter is a key part of the pilot.**

## 3.11 OpenStreetMap

- **Licence:** road network under ODbL [Certain].
- **Condition tags:** OSM `smoothness` and `surface` tags could act as weak condition labels. Our count of them in Delhi failed, because the Overpass server timed out, so it is repeated in Week 0.

## 3.12 Law and policy

- **Geospatial guidelines 2021:** these limit street-view surveys to Indian entities. We do not survey; we use already-published images. The risk is low [Guessing].
- **Hosting:** in an Indian region anyway.
- **DPDP Rules:**
  - Their main duties start around 13–14 May 2027 [Likely].
  - Mapillary images are already blurred. We store no images and no personal data.
  - Reviewer logins hold names and emails only, so keep that list small and delete it after the demo.
- **Political care:** a map calling named agencies' roads "Poor", based on dated images, can embarrass the agencies. So:
  - keep the link private;
  - watermark every view with "Prototype. Visual screening from open imagery dated …";
  - do not publish agency league tables.

## 3.13 AI model choice (research of 11 December 2026)

The full evidence, with a source for every claim, is in `docs/research/2026-12-11_model_choice.md`.

**Why RF-DETR was chosen, and what still holds:**

- **Licence.** Ultralytics YOLO is AGPL-3.0 [Certain]. RF-DETR's code and **every segmentation size from Nano to 2XL** have been Apache-2.0 since release 1.4.1 (30 January 2026). Only some detection sizes and the `rfdetr[plus]` extra use Roboflow's Platform Model License [Certain].
- **Accuracy.** On COCO, RF-DETR Seg-2XL reaches 49.9 mask AP, level with Mask2Former Swin-L (50.1). On RDD2022, RF-DETR Medium beats YOLOv8m (65.1 against 62.0 mAP@50) [Likely: one independent re-run on its own split, not the challenge test set].
- **Small data.** Its DINOv2 backbone learns well from few labels.

**What RF-DETR cannot do:**

1. **Areas.** It outputs objects only. It cannot mark the carriageway (the denominator of every %), dust, ravelling or vegetation.
2. **Thin cracks.** Cracks are the weakest class for every detector on RDD2022 (about 56 mAP@50 against 74 for potholes). The only street-level study of crack masks found the model and the annotators split crack networks differently.
3. **RDD2022.** RDD has boxes only, so RF-DETR segmentation cannot be trained on it directly.

**What IRC:82 actually measures.** IRC:82-2015 and IRC:82-2023 both record cracking as the **area of pavement affected** (L × B on the survey form), not the area of the cracks themselves. Neither gives a rule for turning a crack's length into an area [Certain, read 11 Dec 2026]. Crack-pixel area would rate every road too well: a 10 m crack 3 mm wide is 0.03 m² of pixels but 2 m² of affected area at a 0.2 m strip.

**Design consequence: two models.**

| Model | Classes | Why |
|---|---|---|
| **A. RF-DETR segmentation** (Large, then XL or 2XL) | Pothole, patch, C&D debris, edge break, point assets | Compact, countable objects; its strength |
| **B. DINOv2 area model** (EoMT on DINOv2 ViT-B or ViT-L; DINOv2 + DPT as the baseline) | Paved and unpaved carriageway, alligator cracked area, linear-crack band, ravelling, dust, footpath or kerb, vegetation | Areas, not objects. On Cityscapes, a DINOv2-B model trained on 186 labelled frames beat a ResNet-101 trained on 1,488 (80.8 against 78.0 mIoU) [Certain] |

- **Why EoMT, not "DINOv2 + Mask2Former":** Hugging Face's Mask2Former supports only Swin backbones, and the official repo has been archived since 2022. EoMT is the maintained equivalent: MIT, in Hugging Face transformers, within 0.3–0.5 mIoU of the hand-built version at ViT-L [Certain]. A bake-off on the Delhi validation split picks between EoMT and the DPT baseline.
- **Why not one panoptic model:** every frame would need every pixel labelled. It also could not use RDD boxes, and any change to an object class would retrain the whole model and shift the denominator.

**Licences of the parts:**

| Use | Exclude |
|---|---|
| `rfdetr` without extras (Apache-2.0); DINOv2 (Apache-2.0 since August 2023); EoMT (MIT); Hugging Face transformers (Apache-2.0); SAM 2.1 (Apache-2.0) | Ultralytics YOLO (AGPL); `rfdetr[plus]` (Platform Model License); SegFormer (NVIDIA, research only); Mask2Former's released weights (CC BY-NC 4.0); DEIMv2 (non-commercial since 24 August 2026); any checkpoint trained on Cityscapes, ADE20K or Mapillary Vistas, even if tagged MIT. DINOv3 and SAM 3 use custom Meta licences with a military-use clause and terms Meta may change, so they stay out of the product |

**Residual risk in the chosen model:** RF-DETR-Seg was pretrained on Objects365, whose terms say "academic purpose only". Roboflow releases the weights as Apache-2.0 but has made no public statement about this. We ask Roboflow in writing (Section 16.2) and keep a fallback trained only on our own data (Section 14).

---

# 4. Scope

## 4.1 Modules

| ID | Module | In the lean demo (M1)? |
|---|---|---|
| O1 | Coverage audit and zone choice | Yes |
| O2 | Road network and 100 m sections | Yes |
| O3 | Image ingestion: freshness and quality filters, frame choice, 360° handling | Yes |
| O4 | Distress AI and a review queue | Yes (first model trained on RDD2022 alone) |
| O5 | Asset inventory from Mapillary map features | Yes |
| O6 | Indices: IRC:82 visual subset, URCI-visual, data-quality grade | Yes (IRC and URCI) |
| O7 | Dust-risk ranking (open-data version) | No |
| O8 | Decision support: treatments, costs, ranking, budget slider | Simple version |
| O9 | Expert rating portal and the Method Lab | No |
| O10 | NSV import stub, tested on a made-up file in the NSV format | No |
| O11 | Online showcase: app, guided tour, video, offline copy | Basic |

## 4.2 Out of scope

- Ride quality and IRI.
- Rut depth, settlement, shoving and structural tests.
- Traffic counts.
- A mobile app, live updates or user accounts beyond the reviewers.
- Any field work in NCR.

## 4.3 Zone choice

The zone is chosen by a **coverage score** in Week 0 (Appendix B), not by guesswork.

| Candidate | What we expect | Risk |
|---|---|---|
| **D1: Central New Delhi** (Lutyens' area, Lodhi Road, India Gate radials) | Dense coverage; mostly NDMC and CPWD roads, some PWD [Likely] | Well-kept roads, so few defects |
| **D2: South Delhi corridors** (Lajpat Nagar, Greater Kailash, Chirag Delhi, Kalkaji, and Ring Road stretches if covered) | Patchy coverage; more varied condition | Gaps; mixed dates |
| **D3: Best-covered corridor in Gurugram, Noida, Haryana or UP** | Links to CRRI's agreements with those states | Unknown coverage |
| **H: The team's home city** (optional) | Our own capture is possible, giving real field truth | Not Delhi |

**Gate G0 (end of Week 0):**

- **Pass:** we need **at least 40 km of road with grade A or B coverage**: at least half of each section seen in images taken within the last 24 months (Appendix B).
- **If it fails:**
  - first, widen the age limit to 36 months and mark those sections "older imagery";
  - if it still fails, add D3 or H.

The demo should cover at least **two zones**: D1 to show Delhi, and one zone with worse roads to show the AI finding damage.

---

# 5. System design (senior software engineer view)

## 5.1 Principles

1. **Results computed in advance, served as static files.** All heavy work runs offline in batches. The web app reads ready-made map tiles and JSON from a CDN.
   - Nothing on the demo path can run out of memory or time out.
   - Running costs stay close to zero.
2. **Every number can be traced.** Each section result records:
   - the image IDs it came from;
   - the model version;
   - the rules-file version;
   - the release ID.

   "Why is this section Poor?" is answered by a click.
3. **Licence hygiene is built into the code, not left to memory.**
   - Attribution is a component on every view, not something to remember.
   - No original images are stored.
   - The image cache is wiped after inference.
4. **One core for both plans.** The schema, section logic and rules file are the same as in `rams_prototype_plan.md` (its Appendices A and B). Only the input stage differs: Mapillary instead of our own camera.
5. **Reproducible releases.** A release (for example `r2027-01-08`) is a frozen set of files with checksums. The demo runs on a frozen release, never on a release still being built.

## 5.2 Architecture

```
OPEN SOURCES                           BATCH PIPELINE (Python, Docker)
Mapillary API (images, features) ----> 1 coverage audit
OSM / Overture (roads) --------------> 2 network + 100 m sections
RDD2022, BharatPotHole (training) ---> 3 frame selection (fresh, good)
Sentinel-2 L2A, WorldCover ----------> 4 inference (RF-DETR + DINOv2, GPU)
CPCB / OpenAQ (air context) ---------> 5 ground projection + de-dup
CAQM releases (dust flags) ----------> 6 section aggregates + grade
DSR rates (costs) -------------------> 7 indices: IRC:82, URCI, DPI
                                       8 treatments, costs, ranking
                                       9 export frozen release
                                         (PostgreSQL + PostGIS inside)
                                                 |
                                                 v
ONLINE
  Static web app (React + MapLibre + MapillaryJS) on a CDN
      reads PMTiles + JSON + Parquet from the frozen release
  Small API (FastAPI) on 1 VM in India: expert portal, feedback
```

## 5.3 Components and licences

| Part | Choice | Licence |
|---|---|---|
| Database | PostgreSQL 16 + PostGIS | PostgreSQL licence / GPL-2 (PostGIS, used as a server, not distributed) |
| Geo processing | Python: GeoPandas, Shapely, PyProj, Rasterio | BSD / MIT style |
| Map matching of image tracks | Valhalla Meili | MIT [Certain] |
| Vision model A (objects) | RF-DETR segmentation, Large then XL or 2XL; the `rfdetr` package without the `[plus]` extra, version pinned | Apache-2.0 [Certain]; pretrained on Objects365, see Section 3.13 |
| Vision model B (areas) | EoMT on a DINOv2 ViT-B or ViT-L backbone, with DINOv2 + DPT as the baseline, via Hugging Face transformers | MIT (EoMT); Apache-2.0 (DINOv2, transformers) [Certain] |
| Labelling aid | SAM 2.1: click-assist in CVAT, and pothole masks from RDD boxes | Apache-2.0 [Certain] |
| Labelling | CVAT | MIT |
| Satellite data | Sentinel-2 L2A from an open STAC catalogue; ESA WorldCover | Copernicus open licence; CC BY 4.0 [Likely] |
| Analytics and export | DuckDB, GeoParquet | MIT |
| Map tiles | tippecanoe to PMTiles | BSD-2 / BSD-3 [Likely] |
| Web map | MapLibre GL JS | BSD-3 [Certain] |
| Image viewer | MapillaryJS | MIT [Likely] |
| Front end | React + Vite | MIT |
| API | FastAPI | MIT |
| Hosting | Static files on a CDN (e.g. Cloudflare Pages + R2) plus one small VM in an Indian region for the API and database | Commercial services |

**No AGPL components** anywhere: no Ultralytics YOLO, and no AGPL map servers.

**No non-commercial weights either:** the excluded models and checkpoints are listed in Section 3.13. A CI check fails the build if any of them is installed or loaded, and a copy of each pinned dependency's LICENSE file is stored with the release, because licences do change (DEIMv2 became non-commercial in August 2026).

## 5.4 Data model

Reuse the field plan's tables: `agency`, `link`, `section`, `detection`, `defect`, `config_version`, `section_result`. Add these:

| Table | Key fields | Purpose |
|---|---|---|
| `mly_image` | `image_id` (Mapillary), `sequence_id`, `captured_at`, `camera_type`, `make`, `model`, `quality_score`, `geom` (computed), `compass` (computed), `is_pano` | Metadata only, never pixels |
| `frame_pick` | `section_id`, `image_id`, `direction`, `reason`, `rank` | Why each frame was chosen |
| `coverage` | `section_id`, `observed_fraction`, `newest_capture`, `median_capture_age_days`, `n_images`, `grade` (A/B/C) | Data-quality grade per section |
| `mly_feature` | `feature_id`, `class_value`, `geom`, `first_seen`, `last_seen` | Asset inventory from Mapillary map features |
| `expert_rating` | `rating_id`, `rater_id`, `section_id`, `defect`, `band` (Good/Fair/Poor), `overall`, `is_repeat`, `created_at` | Blind ratings for validation |
| `dust_flag` | `stretch_name`, `drive_date`, `source_url`, `geom` (digitised), `agency` | CAQM-flagged stretches, used as weak labels |
| `release` | `release_id`, `created_at`, `model_version`, `rules_version`, `checksums` | Freezing results for reproducibility |

## 5.5 Pipeline steps

1. **Coverage audit (Appendix B).**
   - Cut the zone into cells under 0.01 square degrees.
   - Pull image metadata with `/images?bbox=...` (fields in Appendix A).
   - Match each image to the nearest road whose direction agrees within 30°.
   - Compute the share of each section that is "observed".
2. **Frame selection.** For each section and direction, keep up to 25 frames, one every 4 m or so. Rules:
   - prefer the newest capture date;
   - prefer `quality_score` of 0.5 or more;
   - prefer perspective cameras over 360°;
   - prefer daytime images (judged by sun elevation at `captured_at`);
   - take one sequence per section, so lighting and camera stay consistent.

   Record the reason for each pick.
3. **360° images.** Render two flat views, along and against the road direction, with a 90° field of view tilted 15° down. Treat these as perspective frames with known geometry.
4. **Inference.**
   - Download each thumbnail at 2048 px. Run the model. Keep the masks. Delete the image.
   - The cache lasts one batch.
5. **Ground projection.** This is the hard part and is set out honestly in Section 7.6.
   - The road area in each frame is limited to 3–15 m ahead.
   - Detections from neighbouring frames are merged within 1.5 m, so one pothole counts once.
6. **Section aggregates.**
   - The share of the observed road area with each distress type, with a 90% interval.
   - Counts per 100 m.
   - The observed fraction.
   - A grade: A, B or C.
7. **Indices.** Read from the rules file (Section 8 and Appendix C).
8. **Treatments, costs and ranking.** Same logic as the field plan, Section 10.
9. **Export.**
   - PMTiles for the map.
   - Per-section JSON for the details drawer.
   - Parquet for the Method Lab.
   - A manifest with checksums.

## 5.6 The online showcase

| Screen | What it shows | The point it makes |
|---|---|---|
| 0. Landing page (public, no data) | A 90-second story, a video, and "Request access" | First impression |
| 1. Data and coverage | Where imagery exists, how old it is, and what is grade A, B or C | We are honest about coverage before showing results |
| 2. Condition map | Sections coloured by URCI or IRC:82 visual, with a freshness filter | The headline result |
| 3. Section drawer | MapillaryJS viewer with our detections drawn over it, a table of distresses with intervals, the rule trace, image dates and the grade | Every number traced to its images |
| 4. Dust risk | DPI-open percentile, CAQM-flagged stretches, bare-soil layer, air-quality stations | The link to air quality |
| 5. Assets | Signs, street lights and manholes from Mapillary map features | RAMS is about assets, not only pavement |
| 6. Work plan | Treatment per section, cost, ranked list, budget slider, CSV/PDF export by agency | Decision support, which is where the value is |
| 7. Method Lab | Benchmark scores, expert agreement, test-retest, failure gallery | The page the scientist will read |
| 8. Pilot path | The NSV import stub on a made-up file; the pilot timeline | What comes next with CRRI |
| 9. Data and licences | Every source, licence and attribution | Due diligence |

**Engineering targets:**

- The first map appears in under 3 seconds on a 4G connection.
- The bundle is under 1 MB of JavaScript, not counting MapLibre.
- It works on a projector at 1280×720 and on a phone.
- It is usable without the API: the expert portal is the only part that needs it.

**Access:** reviewers get a magic link or a shared passcode, and access is removed after the demo. A visible watermark on every page reads "Prototype: visual screening from open imagery; dates shown per section".

**Demo delivery:**

1. Primary: screen-share from a laptop running the frozen release.
2. Backup 1: the same release served by a local static server on the laptop, with no internet. MapillaryJS needs internet, so the offline copy shows still crops of our own overlays on blurred thumbnails, kept only for the demo [Guessing whether this fits Section 11: ask Mapillary, or use detection outlines without the image].
3. Backup 2: an 8-minute recorded walkthrough.

## 5.7 Testing

- **Golden tests:**
  - the IRC:82 worked example (inputs 9, 8, 0, 0.09, 5, 4, 9 give 1.3, Fair);
  - the IRC:82 visual subset rules;
  - the URCI deduct curves;
  - DPI monotonicity: more dust can never lower the score.
- **Geometry tests:** section cutting, image-to-road matching on 100 hand-checked images (Gate G1), and the panorama crop maths.
- **Reproducibility:** rebuilding a release from the same inputs gives identical checksums.
- **Front end:** Playwright smoke tests on all ten screens, and a Lighthouse performance score of at least 85.
- **Licence tests:** a check that fails the build if any image URL points to our own storage, or if the attribution component is missing from a map view.

## 5.8 Security and privacy

- **Tokens:**
  - The Mapillary token used for ingestion stays on the server.
  - The viewer uses a separate client token, restricted to our domain. Client tokens are meant to sit in browser apps.
- **Personal data:** no personal data beyond reviewers' names and emails. We delete it after the demo.
- **Mapillary safeguards (Section 12):** no image is kept after inference, and the code never tries to unblur.
- **Basic hardening:** HTTPS only, rate limits on the API, backups of the ratings table.

---

# 6. Data catalogue

| # | Dataset | Used for | Licence | Access | Label |
|---|---|---|---|---|---|
| 1 | Mapillary images and metadata | Distress AI, image viewer | CC BY-SA + Mapillary terms | API v4, free token | [Certain] |
| 2 | Mapillary map features (points, signs) | Asset inventory | Mapillary terms; no separate licence stated | API v4 and vector tiles | [Certain] |
| 3 | OpenStreetMap | Network, road class, names | ODbL | Geofabrik extract | [Certain] |
| 4 | Overture transportation | Cross-check of road class | ODbL | Cloud files | [Likely] |
| 5 | RDD2022 India, RDD2020 India | Pre-training | Unconfirmed (blank on figshare) | Figshare, Mendeley | [Certain] blank |
| 6 | BharatPotHole | Extra training data | Unknown | Paper's link | [Likely] |
| 7 | Sentinel-2 L2A | Bare-soil index | Copernicus open licence | STAC (Earth Search) | [Likely] |
| 8 | ESA WorldCover 2021 | Base land cover | CC BY 4.0 | Cloud files | [Likely] |
| 9 | CPCB / DPCC stations | Air-quality context | GODL (claimed) | data.gov.in API, OpenAQ v3 | [Likely] |
| 10 | CAQM press releases | Weak dust labels | Government publication | caqm.nic.in, PIB | [Certain] |
| 11 | NEERI–CRRI road-dust report, CRRI deposition study | Dust priors | Publication | CAQM site; ask CRRI | [Likely] |
| 12 | CPWD Delhi Schedule of Rates 2023 | Treatment costs | Government publication | CPWD site | [Likely] |
| 13 | IRC:82-2015 | Rating rules | Indian standard | Public copy | [Certain] |
| 14 | PWD Delhi pothole totals, PWD Sewa statistics | Context only | Government publication | News, portal | [Likely] |
| 15 | WorldPop or GHSL population | Exposure weight for ranking (optional) | CC BY 4.0 | Download | [Likely] |

---

# 7. AI pipeline (senior scientist and ML engineer view)

## 7.1 Classes

These are visual classes only. The names map to RDD codes and IRC:82 defects.

| Class | Model | Label shape | Source labels | Feeds |
|---|---|---|---|---|
| Pothole | A | Polygon per pothole | RDD D40; IRC:82 potholes | IRC:82, URCI, treatments |
| Alligator crack | B | One polygon around the whole cracked zone | RDD D20 | IRC:82 cracking, URCI |
| Linear crack (longitudinal and transverse merged) | B | Centreline polyline, trained as a thin band | RDD D00 and D10 | IRC:82 cracking, URCI |
| Ravelling or fretting | B | Area polygon | Our own labels | IRC:82 ravelling, URCI, DPI |
| Patch | A | Polygon per patch | Our own labels | IRC:82 patching, URCI |
| Edge break or broken kerb line | A | Polygon per stretch | Our own labels | URCI, DPI (exposed soil) |
| Visible dust or sand on the carriageway | B | Area polygon | Our own labels | DPI |
| C&D waste or debris pile on the road or kerb | A | Polygon per pile | Our own labels | DPI, agency work list |
| Road surface: paved and unpaved carriageway, footpath or kerb, vegetation | B | Coarse area polygons, with "ignore" for unclear pixels | Our own labels only. Not open segmentation models: those are trained on non-commercial data (Section 3.5) | Denominator for % area |

**Model A** is RF-DETR segmentation (objects). **Model B** is the DINOv2 area model (Section 3.13). Cracked, ravelled and dusty pixels are sub-classes of the carriageway, so they count in the denominator.

Our own labels need about **600–1,000 instances per new class**. That is the main labelling effort.

## 7.2 Data and splits

- **RDD2022 India:** it has boxes only, so it trains an RF-DETR **detection** model (Nano to Large) for the sanity score V2. India has only 68 transverse cracks, which is why linear cracks are merged.
  - SAM 2.1, prompted with the boxes, may turn **pothole** boxes into masks, each checked by a person.
  - Never for cracks: SAM, SAM 2 and Grounded-SAM fail on cracks [Certain, UDTIRI-Crack benchmark].
  - RDD Japan and Czech are not used: they carry the same RDD2020 licence question as India.
- **Two training lineages until the RDD licence is confirmed:**
  - a **clean lineage**, trained only on our Delhi labels;
  - an **RDD-pretrained lineage**.

  Only the clean lineage is released. The Method Lab reports what RDD adds. Pre-training "for research only" does not remove the licence risk, because the weights carry into the released model.
- **Delhi fine-tuning:**
  - label **1,500–2,500 Delhi Mapillary frames**;
  - mine them **40% from the model's uncertain or likely-positive frames, 30% at random and 30% from the worst-looking corridors**, so defects are not too rare to learn.
- **Splits that avoid leakage:** split by **sequence and by area**:
  - **70/15/15** for train, validation and test, with all test areas held out geographically;
  - never put frames from one sequence on both sides.
- **Test-retest set:** sections that have **two or more captures at least one month apart**. They are used only for the stability test.

## 7.3 Labelling

- **Tools and people:** CVAT, two remote annotators, and a labelling guide written with the pavement advisor (the same guide as the field plan, Appendix C).
- **Quality control:**
  - a 10% double-labelled overlap;
  - agreement between the two annotators reported per class;
  - disagreements settled by the advisor.
- **Blurred areas:** anything Mapillary has blurred is marked "ignore". We never label people or vehicles.
- **Shapes** (Section 7.1):
  - Objects (Model A) are drawn as one polygon each.
  - Alligator cracking is one polygon around the whole cracked zone. Linear cracks inside it are not labelled separately.
  - **Linear cracks are centreline polylines, not boxes.** A box around a diagonal crack measures mostly sound road.
  - Areas (Model B) are coarse polygons. They take about 7 minutes a frame, against about 90 for fine, every-pixel labelling [Likely, Cityscapes figures].
  - Hairline cracks are labelled only in the near field (Section 7.6).
- **The labelling guide (Task 1.5) must follow these shapes.** The first draft drew linear cracks as boxes.

## 7.4 Training

- **Model A (objects):** RF-DETR segmentation, **Large first, then XL or 2XL** if the validation split shows a gain.
  - All segmentation sizes from Nano to 2XL are Apache-2.0. Seg-Max is not on that list, so it is not used.
  - Larger sizes help small objects most: on COCO, small-object mask AP rises from 25.5 (Medium) to 33.9 (2XL) [Certain, RF-DETR paper]. Potholes and edge breaks are small in Mapillary frames, and speed does not matter here.
  - Small datasets need more than 100 epochs; use early stopping.
  - Input size: check the valid multiple first. The training docs say "divisible by 56", which 1024 and 1280 are not. Try tiling the near-field lower half of the frame.
- **Model B (areas):** EoMT on DINOv2 ViT-B, then ViT-L, against a DINOv2 + DPT baseline.
  - Start from raw DINOv2 weights, never from Cityscapes, ADE20K or Vistas checkpoints.
  - EoMT is weak at ViT-S, so ViT-B is the smallest size used.
  - A bake-off on the Delhi validation split picks the head. The rule for picking is written down before training.
- **Fallback for the Objects365 risk:** if Roboflow cannot confirm the RF-DETR weights (Section 3.13), train EoMT in instance mode on raw DINOv2, on our data only. Measure its cost on the first 800 Delhi frames.
- **Augmentation for open imagery:**
  - motion blur;
  - JPEG artefacts;
  - exposure changes and hard shadows;
  - simulated fisheye distortion;
  - scale jitter.
- **Calibration:** temperature scaling on the validation set, so that confidence scores mean something for the review queue.
- **Compute:** a rented GPU, about **40–80 hours** in total for Model A, plus perhaps **20–40 hours** for Model B and its bake-off [Guessing]. Inference on 50,000 frames takes a few GPU-hours for both.

## 7.5 Review queue

The queue holds:

- detections with middling confidence;
- every pothole on an arterial road;
- every section whose grade would change because of a single detection.

The pavement advisor reviews these remotely in a simple web page. Every review is logged and **reported separately** in the Method Lab: "AI alone" against "AI plus review".

## 7.6 From pixels to area: the honest version

IRC:82 uses **% of road area**. From one uncalibrated camera, area is the weakest link. We take three steps, best first:

1. **Metric ground plane from Mapillary's 3D reconstruction.** Where `sfm_cluster` points exist for a sequence, fit a ground plane under the camera. This gives camera height and tilt, then a metric projection 3–15 m ahead [Guessing whether point density is enough; test in Week 1 on 10 sequences].
2. **Known-size check.** Lane markings are a standard 3.0–3.5 m apart on urban arterials [Likely]. Use them to check the scale per sequence. Flag any sequence where the two methods differ by more than 20%.
3. **Fallback: ordinal only.**
   - Where neither works, report the **share of visible road pixels** inside a fixed near-field zone.
   - Map that share to the Good/Fair/Poor bands, not to a number.
   - Mark the section "area approximate".

**What "area" means for each defect.** IRC:82 scores the area of pavement **affected** (L × B on its survey form), not the area of crack pixels. It has no rule for turning a crack's length into an area (Section 3.13). So, on the ground plane:

- alligator cracking, patches, potholes and ravelling are measured as region areas;
- **linear cracks are measured as centreline length × 0.2 m.** This width is a **project convention** taken from China's JTG 5210-2018, not an IRC rule. The pavement engineer confirms it, and it is a value in the rules file;
- crack-pixel area is never used for rating;
- grid-cell counting (0.1 m cells, as in JTG 5210) is computed only as a check for the Method Lab.

**How the two models are merged:**

- The denominator is Model B's carriageway inside the 3–15 m zone, projected to the ground.
- Model A's objects are clipped to that carriageway.
- A pothole inside a cracked area is subtracted from the cracked area (the FHWA LTPP rule).

**What the % covers.** One camera sees about 1–1.5 lanes, while IRC's denominator is all lanes in one direction. Sections therefore report "% of the observed carriageway", labelled as the condition of the surveyed lane. They also keep the raw m², so that contract limits written in m² can be checked.

**Where labelling effort pays.** On a 7 m carriageway, 5% of a 100 m section is 35 m². That is 175 m of linear crack at 0.2 m. Cracking grades are therefore driven mostly by alligator and block areas, so careful alligator polygons in the near field matter more than hairline cracks far away.

Every section shows **which method was used**. The Method Lab reports how much area estimates differ between methods, and against the home-city tape measurements if that track runs.

## 7.7 Metrics

| Level | Metric | Data |
|---|---|---|
| Objects (Model A) | Precision, recall, F1 per class at IoU 0.5; pothole area error | Delhi test areas; RDD India hold-out as a sanity check |
| Areas (Model B) | IoU for the carriageway (the denominator), cracked area, ravelling and dust; section-level cracking-% error | Delhi test areas |
| Section | Weighted kappa (IRC:82 band) and ICC (URCI) against expert ratings | Expert portal (Section 9) |
| Stability | Change in URCI between two captures of the same section | Test-retest set |
| Ranking | Spearman correlation of the work-list rank against the experts' rank | Expert portal |
| Effort | Share of detections sent to review; minutes of review per km | Review logs |

---

# 8. Indices

All weights, thresholds and curves live in the versioned rules file (Appendix C). Nothing is hard-coded.

## 8.1 IRC:82 rating, visual subset, shown as bounds

IRC:82-2015 (urban, Table 5.3 and Appendix 4) rates **seven** defects. A camera can see four of them:

- **Visible:** cracking, ravelling, potholes, patching.
- **Not visible:** shoving, settlement, rut depth.

Rather than pretend, we compute the official formula twice:

- **Upper bound:** the three unseen defects set to "Good".
- **Lower bound:** the three unseen defects set to "Fair".

We show the result as a range, for example **"IRC:82: 1.8–2.2 (4 of 7 defects seen)"**. It is never called the official rating. The golden test (inputs 9, 8, 0, 0.09, 5, 4, 9 give 1.3, Fair) runs on the full seven-defect function.

**Talking point carried over from the field plan:**

- Appendix 4 gives potholes the lowest weight (0.5).
- A road with 2% of its area in potholes and nothing else wrong still rates "Good".
- That is why we rank on URCI, not on the IRC rating.

**IRC:82-2023.** A second revision (July 2023) exists [Certain, read 11 Dec 2026]:

- **Unchanged:** the cracking bands, and recording each defect as L × B.
- **Potholes:** counted in "pothole units", the affected area ÷ 0.1 m². So one 0.5 m² pothole is 5 units, and potholes need ground-plane area, not detection counts.
- **Removed and added:** shoving and settlement are dropped, and roughness (IRI) bands are added.
- **New 0–100 PCI:** the four defects a camera can see carry only 0.46 of its weight. IRI and rut depth need instruments.

The two editions can disagree sharply on the same road. The rules file gets a 2023 profile next to the 2015 one; the pavement engineer decides which the demo shows, and whether 2023 counts are read per section or per km. A 2024 draft amendment corrects the pothole equation; whether it was notified is unverified.

## 8.2 URCI-visual v0 (0–100)

- **Deducts:** one deduct curve per visible distress. One distress alone at the IRC Good/Fair threshold gives URCI 70; at the Fair/Poor threshold it gives 40.
- **Combining:** largest deduct + 0.5 × second + 0.25 × the rest.
- **Bands:** 70 and above is Good, 40–69 is Fair, below 40 is Poor.
- **Must-do flag:** potholes over 0.5% of area on an arterial.
- **Uncertainty:**
  - Bootstrap over the frames of a section to get a 90% interval.
  - If the interval crosses a band boundary, the section is shown as **"borderline"**.
  - If the area method is ordinal only (Section 7.6), the section gets a band but no number.

## 8.3 Data-quality grade (A, B, C)

| Grade | Observed share of section | Newest image | Camera |
|---|---|---|---|
| A | 80% or more | 12 months or less | Perspective or 360°, with a good SfM fit |
| B | 50% or more | 24 months or less | Any usable camera |
| C | Anything less | Older | Any |

Grade C sections are greyed out on the map and **left out of rankings and validation**. They show "insufficient recent imagery".

## 8.4 Dust Pollution Index, open-data version (DPI-open v0)

AP-42 says emissions per vehicle-km rise almost in step with silt loading and vehicle weight. Totals then scale with traffic. We cannot measure silt, so we build a **ranking from observable stand-ins**:

DPI_raw = S × V × W × E × L

| Term | Meaning | Open-data stand-in | Initial setting [Guessing] |
|---|---|---|---|
| S | Surface dust signal | Percentile mix of the visible dust and debris area (0.5), ravelling area (0.25) and broken-edge share (0.25) | Weights in the rules file |
| V | Traffic volume | OSM road-class weight | Trunk or primary 1.0; secondary 0.6; tertiary 0.35; residential 0.15 |
| W | Heavy-vehicle factor | Truck route or ring-road tag | 1.3 if tagged, else 1.0 |
| E | Nearby exposed soil | Share of bare soil within 50 m (Sentinel-2 bare-soil index, thresholded) | 1 + share (range 1–2) |
| L | Length | Section length | 100 m |

- **Reported as a percentile rank** within the zone (0–100), with a note that it is a ranking, not an emission estimate.
- **Monotonic:** more of any input can never lower the score. There is a test for this.
- **Delhi priors as context:** the 3, 25 and 44 g/m² per day deposition values by road density are shown in the side panel. They are not used to fake an emission figure.
- **Exposure layer (optional):** population within 250 m (WorldPop), so the work list can be sorted by **people exposed**.

---

# 9. Validation without field work

## 9.1 Targets fixed in advance

These targets are written into `validation/prereg.md` and committed to git **before** any test result is computed. Targets are [Guessing]; the point is that they are fixed first.

| ID | Test | Target | If missed |
|---|---|---|---|
| V1 | Per-class accuracy on Delhi test areas. Model A: F1. Model B: IoU and section-level area error | Pothole F1 ≥ 0.55; debris F1 ≥ 0.40. Carriageway IoU, cracked-area IoU, dust IoU and section cracking-% error: targets set in `validation/prereg.md` (Task 3.6), before any test result | Report it; drop any class below its floor (F1 0.30; IoU floor set in the prereg) from the indices |
| V2 | RDD India hold-out F1 (sanity check) | ≥ 0.50 | Check for a data or training bug |
| V3 | Section band agreement, AI against expert consensus (weighted kappa) | ≥ 0.6 good; 0.4–0.6 screening | Below 0.4: present as "assistive only" (Gate G2) |
| V4 | Human-to-human agreement | Reported as the ceiling | AI kappa should reach at least 0.8 × human kappa |
| V5 | URCI agreement, AI against the experts' mean (ICC 2,1) | ≥ 0.6 | Show Bland–Altman plot; explain bias |
| V6 | Test-retest: URCI change between two captures | Within ±10 for at least 80% of sections without visible works | Find unstable classes; tighten frame selection |
| V7 | Work-list order against the experts' order, top 30 (Spearman) | ≥ 0.6 | Revisit the benefit weights |
| V8 | Dust: CAQM-flagged stretches against the rest | AUC ≥ 0.65 if at least 15 flagged stretches fall in covered zones | Otherwise descriptive only; never claimed |
| V9 | Software | All golden tests pass; rebuilt release has identical checksums | Fix before the demo |
| V10 | Area (home-city track only) | Pothole area error (MAPE) ≤ 35% against tape | Use ordinal bands only |

## 9.2 The expert rating portal

- **Sample per rater:**
  - 60 sections stratified by zone and by the AI's predicted band, equal numbers of Good, Fair and Poor;
  - 20 sections drawn at random;
  - 16 sections repeated for an intra-rater check.

  That totals 96 tasks, about 2–3 hours per rater.
- **Each task shows:** 4–6 frames covering the section, with the image date and **no AI overlays** (blind).
- **The rater gives:**
  - an IRC:82 band per visible defect;
  - an overall band;
  - "cannot judge";
  - their confidence.
- **Raters:**
  - the pavement advisor;
  - a second rater, ideally **a CRRI scientist**, which also gets CRRI involved;
  - a third rater if possible.
- **Statistics:**
  - quadratic weighted kappa and ICC(2,1), with bootstrap 95% intervals (2,000 resamples, clustered by corridor, so neighbouring sections do not count as independent);
  - Bland–Altman for URCI.
- **What the sample can show:** with about 80 sections, the interval on kappa is roughly ±0.12 [Guessing]. That is enough to tell 0.4 from 0.7, but not 0.6 from 0.7. We will say so.

## 9.3 What this validation does and does not show

**It shows** that the AI agrees with experts **looking at the same images**.

**It does not show:**

- **Whether the images reflect the road today.** The images may be old.
- **Errors the AI and the experts share,** such as cracks hidden in shadow.
- **Agreement with measured condition.**

A senior scientist will spot this at once. There are two remedies:

- the home-city track (9.4), which measures the gap between image ratings and site ratings;
- overlap with CRRI's survey-vehicle data in the pilot (9.5).

## 9.4 Optional Track H: field truth in the home city (2 days)

- **Day 1: drive.**
  - Drive 15–20 km with a phone or dashcam: perspective camera, a frame every 3 m or so, mid-day.
  - **Upload the sequences to Mapillary.** This tests the same ingestion path and gives the images back to the commons.
  - Optionally, log the phone's accelerometer to show a ride-class demo.
- **Day 2: walk.**
  - Rate 20–30 sections on site with IRC:82 bands. A local civil engineer does this, or the advisor joins by video.
  - Tape-measure 20–30 potholes.
  - Photograph each section.
- **What it gives:**
  1. How far ratings from images differ from ratings on site.
  2. A check of the area methods in Section 7.6 (V10).
  3. A full chain of image → AI → index → site truth.
- **Cost:** ₹8–16k [Guessing].
- **Place in the demo:** shown as the "method check" zone. Delhi stays the showcase.

## 9.5 Pilot path: overlap with CRRI's survey vehicle

**Ask CRRI** for survey-vehicle output on **5–10 km of Delhi roads that also have Mapillary coverage**. The most likely place is central New Delhi.

With that overlap, the AI can be compared directly against measured distress and rut data. This is the first deliverable of the pilot, and the strongest reason for CRRI to take part.

---

# 10. Decision support

Same logic as the field plan (`rams_prototype_plan.md`, Section 10), limited to what images show.

**Treatment rules v0** [Guessing]; to be reviewed by the pavement advisor:

| Condition | Treatment v0 | Unit |
|---|---|---|
| Potholes present; other distress Good or Fair | Pothole repair (hot mix, or cold mix in emergencies) | m² |
| Cracking or ravelling Fair | Micro-surfacing or slurry seal | m² |
| Cracking or ravelling Poor, or URCI below 40 | Mill and resurface (about 40 mm bituminous concrete) | m² |
| Broken edge or kerb gap | Edge repair and paving the shoulder strip | m |
| Visible dust or C&D waste | Debris removal; mechanised sweeping and water spraying; agency notice | item / km |

**Costs:** rates come from the CPWD Delhi Schedule of Rates 2023. Until a rate is confirmed the app shows **"rate pending"**. Every rupee figure on screen is labelled **"illustrative"**.

**Ranking:**

1. Must-do sections come first.
2. Then sections are ordered by **benefit ÷ cost**, where benefit = (expected URCI gain) × length × traffic weight, optionally × people exposed.
3. A **budget slider** fills the list in that order.

**Scenarios side by side:**

- "worst first";
- "benefit ÷ cost";
- "dust first" (by DPI).

Each shows kilometres moved from Poor to Fair or Good. These are immediate effects only, with no deterioration model in the prototype.

**Exports:**

- a CSV work list per agency;
- a one-page PDF per corridor.

---

# 11. The online demo

## 11.1 Twenty-minute script

| Minutes | Screen | Say |
|---|---|---|
| 0–2 | Landing | "Delhi roads, dust and limited budgets. CRRI's survey vehicle now measures the arterials. This shows the decision layer on top, working today on open data." |
| 2–4 | 1. Coverage | "First, what we can and cannot see: here is the imagery, its age and its gaps." |
| 4–8 | 2–3. Condition map and drawer | Open a Poor section. Show the images, the detections, the rule trace and the IRC:82 bounds. |
| 8–11 | 4. Dust risk | "The same images show visible dust and debris, which CAQM squads also look for. Here is how our ranking compares with their flagged stretches." |
| 11–13 | 5. Assets | Signs, lights and manholes from map features. "RAMS is about assets, not only pavement." |
| 13–16 | 6. Work plan | Move the budget slider and compare the scenarios. Export an agency list. |
| 16–19 | 7. Method Lab | Benchmark, expert agreement, test-retest, failure gallery. "Here is where it fails." |
| 19–20 | 8. Pilot path | The NSV import stub. "Give us 5–10 km of survey data and we will measure ourselves against it." |

## 11.2 Questions to prepare for

| Likely question | Answer |
|---|---|
| "Some of these images are years old." | Every section shows its image date and grade. Grade C is excluded. The pilot uses fresh data. |
| "How do you get % area from one camera?" | Three methods, best first (Section 7.6), and each section says which was used. Where we can't measure, we give bands only. |
| "IRC:82 needs rut depth and settlement." | We show the IRC rating as bounds, with 4 of 7 defects seen. Ranking uses URCI. |
| "Was this checked on site?" | Not in Delhi. The check is against blind expert ratings of the same images. The home-city track measures the image-to-site gap. The pilot overlaps with your survey vehicle. |
| "Can you see dust in a photo?" | Visible deposits and debris, yes. That is the same visual test CAQM squads apply. The dust score is a ranking, not an emission estimate. |
| "Can you use Mapillary for government work?" | Its terms allow training and client services (Section 12), and we have written to Mapillary to confirm. No images are stored. |
| "Why not just use our survey vehicle?" | Exactly: the vehicle is the reference on arterials, and this is the decision layer plus cheap frequent coverage between surveys. |
| "What does it cost to run?" | Compute for 100 km is a few GPU-hours [Guessing: under ₹1,000]. Hosting static files is close to free. The real cost is expert review time. |
| "Is it open source? Will we be locked in?" | Built from open-source parts, with no AGPL. Our IP split is as in the partnership offer. The data stays in open formats (GeoParquet, PMTiles). |

---

# 12. Week by week

Start: Wednesday 9 December 2026. The two holiday weeks are planned as light weeks.

For tasks, owners, effort, deliverables and gates by phase, see `rams_open_data_phase_plan.md`.

| Week | Dates | Work | Gate or milestone |
|---|---|---|---|
| W0 | Wed 9 – Fri 11 Dec 2026 | Register the Mapillary app. Write to Mapillary (Section 12 terms) and to the RDD2022 and BharatPotHole authors (licences). Write and run the coverage audit on D1, D2 and D3, **checking image dates**. Count OSM condition tags. Book the advisor and raters, and send the CRRI requests. Set up the repo, Docker and PostGIS. Copy the rules file from the field plan. Decide on Track H | **G0: at least 40 km of grade A or B coverage** |
| W1 | Mon 14 – Fri 18 Dec | Network and sections. Ingestion, frame selection, 360° crops. Image-to-road match check. Train a first model on RDD India. Labelling guide; annotators start (target 800 frames by W2). Front end: screens 1–2 on PMTiles. Spike: SfM ground plane on 10 sequences (decide the area method) | **G1: at least 95% of 100 hand-checked images matched to the right road and direction** |
| W2 | Mon 21 – Thu 24 Dec | Run the first model on all zones. Projection, de-duplication, aggregates. IRC bounds and URCI. Grades. Section drawer with MapillaryJS overlays. Asset layer | **M1: lean online demo, Thu 24 Dec** (private link; 1–2 friendly reviewers) |
| W3 (light) | Mon 28 – Thu 31 Dec | Fine-tune on Delhi labels (target 1,500–2,500 frames). Sentinel-2 bare soil. Digitise CAQM stretches. DPI-open. **Commit `prereg.md`.** Build the expert portal and sample the rating tasks | Targets committed before scoring |
| W4 | Mon 4 – Fri 8 Jan 2027 | Experts rate (Mon–Wed). Run validation. Decision support: treatments, DSR rates, budget slider, scenarios. Method Lab. NSV import stub. Track H field days, if chosen | **G2 (Thu 7 Jan): kappa below 0.4 means presenting as "assistive only"** |
| W5 | Mon 11 – Fri 15 Jan | Polish, performance and accessibility. Record the backup video. **Freeze the release on Wed 13 Jan.** Dry run on Thu 14 Jan | **M2: online showcase, Fri 15 Jan 2027** |

**Stopping points:**

- If money or time runs short, M1 on 24 December is a complete, smaller demo.
- If G0 fails, Delhi stays as the coverage story, and the zone with damage shown comes from D3 or H.

---

# 13. Team and cost

## 13.1 Roles

| Role | Who | Time | Owns |
|---|---|---|---|
| Tech lead (backend, GIS, data, DevOps) | Mulamatics | Full-time, 5 weeks | Coverage, ingestion, database, pipeline, releases, hosting |
| ML and vision engineer | Mulamatics | Full-time, 5 weeks | Labels, models, panoramas, area methods, validation statistics |
| Front-end engineer | Mulamatics | Half-time, W2–W5 | Web app, Method Lab, performance |
| Pavement advisor (remote) | Retired PWD or CRRI engineer, or an academic | About 6 days | Labelling guide, review queue, ratings, treatment rules, rates |
| Second rater | A CRRI scientist (ask), or another engineer | 2–3 hours of rating, plus calls | Blind ratings |
| Annotators | 2 remote interns (civil engineering or computer science) | About 3 weeks | Labels |
| Track H helper (optional) | A local civil engineer | 1–2 days | Site ratings and tape measurements |

## 13.2 Cash costs

All figures are [Guessing]; check prices before spending.

| Item | Basis | ₹ |
|---|---|---|
| Pavement advisor | 6 days at ₹5–8k | 30–48k |
| Second rater | 2–3 days at ₹4–6k (₹0 if from CRRI) | 0–18k |
| Annotators | 2 people, about 3 weeks of stipend | 22–35k |
| GPU rental | 40–80 hours at ₹60–180 per hour | 3–15k |
| Hosting | VM, CDN and storage for 2 months | 3–15k |
| Domain, screen recording, small extras | | 1–3k |
| Contingency | About 10% | 6–13k |
| **Cash total** | | **₹0.65–1.5 lakh** |
| Track H (optional) | Phone mount, car and fuel for 1 day, local engineer, tape and vests | + 8–16k |

**Team time:** about 2.8 person-months, or **₹2.8–4.1 lakh** at ₹1–1.5 lakh per person-month.

**All-in totals:**

| Version | All-in cost |
|---|---|
| Full prototype | **about ₹3.4–5.6 lakh** |
| Lean demo (M1) | about 1.2 person-months plus ₹0.3–0.6 lakh cash, **about ₹1.5–2.4 lakh** |

**Compared with the field plan** (all-in ₹4–8 lakh), this version saves about **₹0.6–2.4 lakh** and a week. It loses on-site truth in Delhi. Track H and the pilot overlap with CRRI's survey vehicle win most of that back.


**Agent-based option:** AI agents can take most roles, with a human engineer only for sign-off and rating, and humans for the test labels. That brings cash to about **₹0.4–1.8 lakh** and all-in to about **₹0.8–2.4 lakh**. See `rams_open_data_phase_plan.md`, Sections 1.2–1.4, and the agent files in `.claude/agents/`.

---

# 14. Risks

| Risk | Likelihood | Mitigation | Early warning |
|---|---|---|---|
| Delhi imagery is too thin or too old | High | Gate G0; extend the age limit to 36 months with a label; add D3 or H | Coverage audit, W0 |
| Mapillary objects to the use, or the terms are unclear | Medium | Keep the demo private as an evaluation; store no images; fall back to our own Track H images | Reply to the W0 email |
| RDD2022 licence turns out to be restrictive (the India images were first published as CC BY-NC 3.0) | Medium–High | Two training lineages; release only the one trained on our own Delhi labels until the authors confirm (Section 7.2). Research pre-training alone is not a fallback, because its weights carry into the released model | Authors' reply |
| RF-DETR's pretraining on Objects365 ("academic purpose only") makes its weights contested | Low–Medium | Ask Roboflow for a written statement; measure a fallback trained only on our data (Section 7.4) | Roboflow's reply |
| A dependency changes its licence (DEIMv2 did in August 2026) | Medium | Pin versions; store each LICENSE file; CI fails if an excluded package or checkpoint is loaded | Licence check at each upgrade |
| Many camera types (domain shift) | High | Frame selection, augmentation, accuracy reported per camera, drop the worst cameras | Per-camera F1 in W2 |
| Central New Delhi roads are too good to show defects | High | Add D2 and D3; mine likely positives for labelling | First-model counts in W1 |
| Area estimates are unreliable | High | Fall back to ordinal bands; show the method per section | SfM spike in W1 |
| Raters unavailable over the holidays | Medium | Book in W0; the portal works at any time; pay for the time | W3 |
| Holidays cut capacity | High | Front-load W1–W2; keep W3 tasks light | n/a |
| AI accuracy below target (India is the hardest country: best F1 0.58) | High | Present as screening or assistive; review queue; show the human ceiling | Gate G2 |
| CRRI sees this as competing with its survey vehicle | Medium | Position as a complement; NSV adapter; ask for the overlap | Their questions in calls |
| Political sensitivity of naming agencies | Medium | Private link, watermark, no league tables, "illustrative" labels | n/a |
| Connection failure on demo day | Low–Medium | Offline build plus recorded video; hotspot ready | Dry run |
| Mapillary API changes or goes down | Low | Ingest early; keep metadata; frozen release | n/a |

---

# 15. What carries forward to the field pilot

**Kept as is:**

- the schema, sections and referencing;
- the rules file, indices and data-quality grades;
- ranking, budget logic and exports;
- the web app and Method Lab;
- the expert portal and validation statistics;
- release tooling and the NSV adapter.

**Kept as a second data source:** Mapillary ingestion becomes the free "Tier 0" layer of the four-tier plan in `rams_solution_plan.md`. It is useful wherever there is no fresh survey.

**Replaced in the pilot:**

- our own camera ingestion and CRRI survey-vehicle data become the main sources;
- 360° handling stays only for the panoramic images we already use.

---

# 16. Asks and open items

## 16.1 Requests to CRRI

1. **A scientist** to rate about 96 image tasks online (2–3 hours) in Week 4.
2. **Survey-vehicle output for 5–10 km** of Delhi roads that overlap Mapillary coverage, plus its file format.
3. **Silt data** from the 2025 NEERI–CRRI road-dust report, by road type.
4. **Comments** on the URCI anchors and the treatment rules.
5. **Who owns which road** in the chosen zones: PWD, NDMC, CPWD or MCD.
6. **A demo slot** on or after Friday 15 January 2027.

## 16.2 Requests to others

- **Mapillary:** confirm that a road-condition service for public agencies fits Section 12, and say whether offline still frames are allowed.
- **RDD2022 and BharatPotHole authors:** confirm the licence for commercial training. For RDD2022, ask which licence governs the India subset: CC BY-SA 4.0 (GitHub README) or CC BY-NC 3.0 (the RDD2020 deposit on Mendeley). Also ask whether Indian agencies and a commercial vendor may use models and masks derived from it.
- **Roboflow:** a written statement that the Apache-2.0 RF-DETR-Seg weights, pretrained on Objects365 with SAM 2 masks, may be self-hosted in products used by Indian government agencies and by a commercial vendor. Also confirm Seg-Max's licence.
- **MTPDSD and PaveSeg authors** (vehicle-camera pavement images with masks): their licences.

## 16.3 Items to verify

1. The image dates in D1 and D2 (Gate G0).
2. Mapillary's exact rate limits, from the full documentation.
3. Whether `sfm_cluster` has enough points for a ground plane.
4. Earth Engine's commercial terms, against the Sentinel-2 STAC route.
5. The CPCB API licence and key on data.gov.in.
6. The licence of CPCB data in OpenAQ.
7. DSR 2023 rates for each treatment.
8. The PWD 60 ft rule, and NDMC jurisdiction in D1.
9. Whether the CAQM stretch lists are complete, and where each stretch lies.
10. The MapillaryJS licence, and the rule for offline display.
11. ~~What the IRC:82-2023 revision changes (not seen).~~ Read on 11 Dec 2026; see Section 8.1. Still open: whether its 2024 draft amendment was notified, and its PCI curve for cracking.
12. The count of OSM `smoothness` and `surface` tags in Delhi.
13. The valid input-size multiple for RF-DETR segmentation (Section 7.4).
14. Whether `rfdetr` can train segmentation from DINOv2-only weights, without the Objects365 pretraining.
15. The mask format RF-DETR segmentation expects, and that Hugging Face EoMT trains on custom classes with an ignore label.
16. The ground footprint of a pixel at 3–15 m on Mapillary crops: is a 0.2 m crack strip resolvable, and where should the far limit of the zone sit?
17. Which IRC:82 table applies to each Delhi road class: urban (Table 5.3) or highway (Table 5.1).
18. The IDD (India Driving Dataset) licence, which is shown only after login.

---

# Sources

**Open imagery and terms**

- Mapillary Terms of Use: https://www.mapillary.com/terms
- Mapillary API documentation: https://www.mapillary.com/developer/api-documentation
- Mapillary licences (help centre): https://help.mapillary.com/hc/en-us/articles/115001770409-Licenses
- Mapillary point features (42 classes): https://blog.mapillary.com/update/2019/01/23/updating-maps-with-cameras-42-new-point-features.html
- Mapillary forum, no pothole detections: https://forum.mapillary.com/t/how-to-retrieve-images-containing-potholes/7954
- Google Maps Platform AI-training ban (summary): https://conductatlas.com/platform/google-maps/google-maps-platform-terms-of-service/ai-and-ml-training-data-prohibition/

**AI datasets and models**

- RDD2022 paper: https://arxiv.org/abs/2209.08538
- RDD2022 on figshare: https://figshare.com/articles/dataset/RDD2022_-_The_multi-national_Road_Damage_Dataset_released_through_CRDDC_2022/21431547
- CRDDC 2022 results: https://arxiv.org/abs/2211.11362
- RDD2020: https://pmc.ncbi.nlm.nih.gov/articles/PMC8166755/
- iWatchRoad / BharatPotHole: https://arxiv.org/abs/2508.10945
- Indian bus smartphone sensor data: https://data.mendeley.com/datasets/92yrxtv5gn/1
- RF-DETR licensing: https://roboflow.com/model-licenses/rf-detr
- Ultralytics licence: https://www.ultralytics.com/license

**AI model choice (checked 11 December 2026; full list in `docs/research/2026-12-11_model_choice.md`)**

- RF-DETR paper: https://arxiv.org/abs/2511.09554
- RF-DETR licence table and release 1.4.1: https://github.com/roboflow/rf-detr/blob/develop/README.md#license and https://github.com/roboflow/rf-detr/releases/tag/1.4.1
- DINOv2 licence: https://github.com/facebookresearch/dinov2/blob/main/README.md#license
- EoMT code and paper: https://github.com/tue-mps/eomt and https://arxiv.org/abs/2503.19108
- UniMatch V2 (DINOv2 with few labels): https://arxiv.org/abs/2410.10777
- SAM 2 licence: https://github.com/facebookresearch/sam2/blob/main/README.md#license
- Mask2Former model zoo (CC BY-NC weights): https://github.com/facebookresearch/Mask2Former/blob/main/MODEL_ZOO.md
- SegFormer licence: https://github.com/NVlabs/SegFormer/blob/master/LICENSE
- DEIMv2 licence: https://github.com/Intellindust-AI-Lab/DEIMv2/blob/main/LICENSE.md
- DINOv3 licence: https://github.com/facebookresearch/dinov3/blob/main/LICENSE.md
- Objects365 terms: https://www.objects365.org/download.html
- RDD2022 README (CC BY-SA 4.0): https://github.com/sekilab/RoadDamageDetector
- RDD2020 on Mendeley (CC BY-NC 3.0): https://data.mendeley.com/datasets/5ty2wb6gvg/1
- UDTIRI-Crack benchmark: https://arxiv.org/abs/2503.18082
- Street-level crack instance segmentation (UWGB-StreetCrack): https://arxiv.org/abs/2605.26095
- RDD2022 detector re-run (RF-DETR against YOLOv8): https://huggingface.co/dronefreak/rdd2022-yolov8m

**Pavement and dust science**

- IRC:82-2015: https://law.resource.org/pub/in/bis/irc/irc.gov.in.082.2015.pdf
- IRC:82-2023 (an unofficial copy read on 11 Dec 2026; buy the official copy from IRC before citing it): https://cdnc.heyzine.com/files/uploaded/af6fbe7a239154d9200b2ead03429af3946da477.pdf
- China JTG 5210-2018 (0.2 m crack strip; 0.1 m grid): https://xxgk.mot.gov.cn/jigou/glj/202204/P020220425579066545831.pdf
- FHWA LTPP Distress Identification Manual: https://www.fhwa.dot.gov/publications/research/infrastructure/pavements/ltpp/13092/13092.pdf
- EPA AP-42 13.2.1: https://www.epa.gov/sites/production/files/2020-10/documents/13.2.1_paved_roads.pdf
- Delhi and Chennai silt loads (Springer): https://link.springer.com/10.1007/s11869-021-01102-x
- IIT Kanpur consortium report for DPCC: https://www.dpcc.delhigovt.nic.in/uploads/news/819b9fef9cf4a2a574a10d3bbc421cfd.pdf

**Satellite and air data**

- Dynamic World: https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_DYNAMICWORLD_V1
- Bare ground versus built-up confusion: https://www.mdpi.com/2072-4292/16/5/868
- data.gov.in real-time AQI: https://www.data.gov.in/resource/real-time-air-quality-index-various-locations
- OpenAQ data policy: https://docs.openaq.org/docs/data-policy

**Delhi agencies and CAQM**

- CAQM April 2026 Delhi inspection: https://caqm.nic.in/WriteReadData/LINKS/CAQM%20PR%2023_04_2026%20(Delhi%20Inspection)60e03399-fd36-4512-8ca7-5a341b1ec246.pdf
- CAQM October 2026 Ring Road drive: https://dailypioneer.com/delhi/caqm-flags-17-dust-violations-on-ring-road
- CAQM October 2026 dust drive: https://newsonair.gov.in/caqm-conducts-special-drive-to-assess-road-dust-cleaning-operations-in-delhi/
- CRRI survey vehicle, Delhi NCR: https://www.nbmcw.com/news/roads-highways/csir-crri-launches-indigenous-network-survey-vehicle-for-delhi-ncr-urban-road-assessment.html
- News On AIR, 3 August 2026: https://newsonair.gov.in/hi/csir-flags-off-indigenous-network-survey-vehicle-in-new-delhi/
- CRRI survey vehicle page: https://crridom.gov.in/node/396
- PWD pothole figures: https://www.tribuneindia.com/news/delhi/potholed-roads-promise-a-bumpy-ride-fatalities
- PWD Sewa portal: https://pwdsewa.pwddelhi.gov.in
- Delhi road mapping application: https://theprint.in/india/delhi-govt-to-launch-road-mapping-application-for-better-infrastructure-management/2729613

**Law and policy**

- Geospatial guidelines 2021: https://dst.gov.in/sites/default/files/Final%20Approved%20Guidelines%20on%20Geospatial%20Data.pdf
- DPDP Rules 2025: https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/nov/doc20251117695301.pdf

---

# Appendix A. Mapillary ingestion

**Method:**

- Pull metadata for each cell under 0.01 square degrees.
- If a cell returns the full 2,000 results, split it into four and fetch again.
- Filter dates on our side, so we do not depend on search parameters we have not checked.
- Pixels are fetched later, only for chosen frames, and deleted after inference.

```python
import requests

API = "https://graph.mapillary.com/images"
FIELDS = ",".join([
    "id", "captured_at", "computed_geometry", "computed_compass_angle",
    "camera_type", "is_pano", "quality_score", "sequence",
    "make", "model", "width", "height",
])
LIMIT = 2000

def fetch(bbox, token):
    params = {"bbox": ",".join(f"{v:.6f}" for v in bbox),
              "fields": FIELDS, "limit": LIMIT}
    r = requests.get(API, params=params,
                     headers={"Authorization": f"OAuth {token}"}, timeout=60)
    r.raise_for_status()
    return r.json().get("data", [])

def crawl(bbox, token, out):
    minx, miny, maxx, maxy = bbox
    assert (maxx - minx) * (maxy - miny) < 0.01   # API limit
    rows = fetch(bbox, token)
    if len(rows) < LIMIT:
        out.extend(rows)
        return
    mx, my = (minx + maxx) / 2, (miny + maxy) / 2  # dense cell: split in four
    for b in [(minx, miny, mx, my), (mx, miny, maxx, my),
              (minx, my, mx, maxy), (mx, my, maxx, maxy)]:
        crawl(b, token, out)
```

**Frame fetch:**

1. Call `GET https://graph.mapillary.com/{image_id}?fields=thumb_2048_url,camera_parameters,computed_rotation`.
2. Download the thumbnail to a temporary folder, run the model, then delete the image.
3. Store only the masks projected into map coordinates, with the `image_id`.

---

# Appendix B. Coverage score and data-quality grade

1. **Stations:** place stations every 5 m along each section, for each direction of travel. Work in metres (EPSG:32643).
2. **Observed stations:** a station counts as observed when an eligible image meets all three tests:
   - it is 3–15 m behind the station;
   - its camera heading is within 30° of the direction of travel;
   - the station is within ±25° of where the camera looks.
3. **Eligible images:**
   - captured within 24 months (36 months with a label);
   - `quality_score` of at least 0.5, or empty and passed by a person;
   - taken in daylight.
4. **Score:** `observed_fraction` = observed stations ÷ all stations. The grade then follows Section 8.3.
5. **Gate G0:** the total length of grade A and B sections must be at least 40 km.

```sql
WITH elig AS (
  SELECT image_id, geom, compass
  FROM mly_image
  WHERE captured_at >= now() - interval '24 months'
    AND (quality_score IS NULL OR quality_score >= 0.5)
),
hit AS (
  SELECT DISTINCT s.station_id
  FROM station s
  JOIN elig i ON ST_DWithin(s.geom, i.geom, 15)
  WHERE ST_Distance(s.geom, i.geom) >= 3
    -- camera heading roughly along the direction of travel
    AND abs(mod((i.compass - s.bearing + 540)::numeric, 360) - 180) <= 30
    -- station lies in front of the camera
    AND abs(mod((degrees(ST_Azimuth(i.geom, s.geom))
                 - i.compass + 540)::numeric, 360) - 180) <= 25
)
SELECT s.section_id,
       count(h.station_id)::float / count(*) AS observed_fraction
FROM station s
LEFT JOIN hit h USING (station_id)
GROUP BY s.section_id;
```

---

# Appendix C. Rules file additions

These add to the field plan's rules file (`rams_prototype_plan.md`, Appendix B).

```yaml
version: open-v0.1
inherits: field-v0          # IRC:82 ranges and weights, URCI deduct curves

irc82_visual:
  seen: [cracking, ravelling, potholes, patching]
  unseen: [shoving, settlement, rut]
  bounds: {upper: good, lower: fair}     # value given to unseen defects
  label: "IRC:82 bounds ({n_seen} of 7 defects seen)"

urci_visual:
  combine: {largest: 1.0, second: 0.5, rest: 0.25}
  bands: {good_min: 70, fair_min: 40}
  must_do: {pothole_area_pct_gt: 0.5, road_class: [trunk, primary, secondary]}
  uncertainty: {bootstrap: 1000, interval: 0.90, flag_borderline: true}

grade:
  A: {observed_min: 0.80, max_age_months: 12}
  B: {observed_min: 0.50, max_age_months: 24}
  C: {otherwise: true, exclude_from: [ranking, validation]}

dpi_open:
  S_weights: {dust_debris_area: 0.50, ravelling_area: 0.25, edge_break_share: 0.25}
  V_class_weight: {trunk: 1.0, primary: 1.0, secondary: 0.6,
                   tertiary: 0.35, residential: 0.15, unclassified: 0.15}
  W_heavy: {tagged: 1.3, default: 1.0}
  E_bare_soil: {buffer_m: 50, formula: "1 + share"}
  output: percentile_within_zone
```

---

# Appendix D. Repository layout

This folder, `rams-proto/`, holds both the plans and the code.

```
rams-proto/
  *.md *.pdf     the plans (this file, the phase plan, the field plan)
  figures/       coverage screenshots used in this plan
  .claude/       agents/rams-*.md (the 8 role agents)
  handoffs/      <task-id>.md, one note per finished task
  drafts/        emails and notes from rams-writer (the owner sends them)
  ingest/        mapillary.py  osm.py  sentinel2_bare.py  air.py  caqm_stretches.csv
  network/       sections.py  stations.py  coverage.sql
  vision/        train.py  infer.py  pano.py  project.py  dedupe.py  review_queue.py
  indices/       irc82.py  urci.py  dpi.py  grade.py
  rules/         field-v0.yaml  open-v0.1.yaml
  decision/      treatments.py  rank.py  rates.yaml
  validation/    prereg.md  portal/  analysis.ipynb  stats.py
  adapters/      nsv_stub.py  nsv_sample_synthetic.csv
  export/        release.py  tiles.sh  manifest.json
  web/           (React + MapLibre + MapillaryJS)
  api/           (FastAPI: ratings, feedback)
  infra/         docker-compose.yml
  tests/         golden/  geometry/  reproducibility/  licence/  e2e/
```

---

# Appendix E. Online demo-day run sheet

| When | Task |
|---|---|
| T−7 days | Send invitations, the access link and the agenda. Test the reviewers' video platform. |
| T−48 h | Freeze the release and record its checksums. Deploy. Run smoke tests and Lighthouse. |
| T−24 h | Full dry run by someone outside the team, on a slow connection. Record the 8-minute backup video. |
| T−2 h | Warm the CDN. Open the tabs. Start the offline build on localhost. Open the backup video. Have a phone hotspot ready. |
| During | One presenter, plus one operator who watches the chat and the time and keeps a log of questions. |
| Same day after | Send the link (valid 14 days), a one-page summary and the feedback form. Add the questions to the open items. |
| T+14 days | Revoke access. Delete reviewer emails after 30 days. |
