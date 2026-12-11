---
title: "RAMS Open-Data Prototype: Phase-wise Plan"
subtitle: "Six phases from setup to the online showcase, with tasks, owners, gates and costs, and three outline phases for after the prototype"
author: "Mulamatics"
date: "8 December 2026 (working draft)"
---

# How to read this

This document splits `rams_open_data_prototype_plan.md` (the "main plan") into phases. The main plan explains **what** we build and **why**. This one says **who does what, in which order, and how we know a phase is done**.

**How the phases work:**

- Each phase ends with a **gate**: a test that must pass before the next phase starts.
- If a gate fails, the phase says what to do instead.
- **At every gate, run `rams-reviewer` first**, then decide yourself.
- **Stop after Phase 2** if time or money runs short. That is still a complete, smaller demo (Milestone M1).
- Section numbers like "Section 7.6" refer to the main plan.

**Labels:**

| Label | Meaning |
|---|---|
| [Certain] | Checked by us |
| [Likely] | From a reliable source |
| [Guessing] | Our estimate |

All durations and costs are [Guessing].

**Who does the work:** AI agents do most roles, so no engineers or annotators are hired. A few roles must stay human; Section 1.3 explains why. The agents are Claude Code subagents defined in `.claude/agents/`, and each task names its owner.

| Code | Role | Done by | Agent file | Default model |
|---|---|---|---|---|
| TL | Data, GIS, pipeline, releases, hosting | Agent | `rams-data-engineer` | Sonnet |
| ML | Vision models, training, inference, area methods | Agent | `rams-ml-engineer` | Sonnet (Opus for design tasks) |
| FE | Web app and rating portal | Agent | `rams-frontend` | Sonnet |
| PA | Pavement drafts: labelling guide, rules, treatments, rates | Agent drafts; **a human engineer signs off** | `rams-pavement-analyst` | Opus |
| AN | Frame picking, machine pre-labels, label checks | Agent; **humans correct labels and make all test labels** | `rams-label-assistant` | Sonnet |
| SCI | Targets, statistics, validation report | Agent, kept separate from ML | `rams-validator` | Opus |
| QA | Gate checks, licence rules, reproducibility | Agent | `rams-reviewer` | Sonnet |
| BD | Emails, summaries, demo script | Agent drafts; **you send** | `rams-writer` | Sonnet |
| Engineer | Sign-off and expert rating, 2–3 days | **Human** (paid, or a CRRI scientist) | n/a | n/a |
| R2 | Second blind rater | **Human** (ideally a CRRI scientist) | n/a | n/a |
| YOU | Accounts, sending, reviewing agent work, gate decisions, demo | **You** | n/a | n/a |

---

# 1. Phases at a glance

| Phase | Dates | Goal | Ends with |
|---|---|---|---|
| **P0. Setup and go/no-go** | Wed 9 – Fri 11 Dec 2026 | Prove the open data exists, is recent enough, and can be used | **Gate G0:** at least 40 km of grade A or B coverage |
| **P1. Foundation** | Mon 14 – Fri 18 Dec | Tie every chosen image to the right 100 m section; first AI model | **Gate G1:** at least 95% of 100 hand-checked images matched correctly |
| **P2. First results** | Mon 21 – Thu 24 Dec | First end-to-end result on a live map | **Milestone M1:** lean online demo, Thu 24 Dec |
| **P3. Improve** (holiday week, light) | Mon 28 – Thu 31 Dec | Delhi-tuned model, dust layer, validation targets fixed | **Targets committed** to git before any test scoring |
| **P4. Validate and decide** | Mon 4 – Fri 8 Jan 2027 | Measured accuracy; full decision chain | **Gate G2 (Thu 7 Jan):** expert agreement decides how we present it |
| **P5. Showcase** | Mon 11 – Fri 15 Jan 2027 | A demo that cannot fail | **Milestone M2:** online showcase, Fri 15 Jan 2027 |
| P6. CRRI data join (outline) | After the demo, 4–6 weeks | Compare against CRRI's survey vehicle | A joint comparison report |
| P7. Field pilot (outline) | Per the field plan | Own camera and 50–100 km with an agency | Pilot results |
| P8. Programme (outline) | Per the RAMS solution plan | Scale to the partner states | Programme roll-out |

## 1.1 Timeline by workstream

```
Workstream          P0     P1      P2      P3      P4      P5
                    9-11   14-18   21-24   28-31   4-8     11-15
                    Dec    Dec     Dec     Dec     Jan     Jan
Coverage and zone   ███
Network and frames         █████
AI labels                  █████   ████    ████
AI models                  ███     ████    ███
Indices and grades                 ████            ██
Dust layer                                 ████
Validation                         ·       ██      █████
Decision support                   ██              █████
Front end                  ██      ████    ██      ████    █████
Partners and legal  ███    ·       ·       ·       ██      ███
Gates               G0     G1      M1      prereg  G2      M2
```

## 1.2 Effort and cash by phase (agent-based)

All figures are [Guessing].

**Agent usage is not free.** It is billed per use, or counts against a subscription's limits. As a reference, the research and planning session that produced these documents used about $130 (around ₹11k) of model usage.

| Phase | Your time (person-days) | Cash (₹) | Main cash items |
|---|---|---|---|
| P0 | 1.5 | 3–10k | Agent usage, domain |
| P1 | 1.5 | 9–31k | Agent usage, engineer ½ day (guide), GPU, hosting, labelling helper (optional) |
| P2 | 1.5 | 8–31k | Agent usage, engineer ½ day (review), GPU, hosting |
| P3 | 0.5 | 3–18k | Agent usage, GPU, labelling helper (optional) |
| P4 | 2 | 10–51k | Agent usage, engineer 1–2 days (ratings and sign-off), second rater (₹0 if CRRI) |
| P5 | 3 | 5–26k | Agent usage, hosting |
| Contingency (about 10%) | | 4–17k | |
| **Total** | **about 10** | **₹0.4–1.8 lakh** | |
| Optional Track H (inside P4) | +2 | +8–16k | Local engineer, car, kit |

**Compared with the staffed plan:**

| | Staffed plan (main plan Section 13) | Agent plan |
|---|---|---|
| Engineering team | 2.8 person-months, ₹2.8–4.1 lakh | Agents, plus about 1.5–2 hours a day of your review |
| Agent usage | n/a | ₹20–85k |
| Pavement advisor | 6 days, ₹30–48k | Engineer 2–3 days for sign-off and rating, ₹10–24k |
| Annotators | 2 people for 3 weeks, ₹22–35k | ₹0–12k: agent pre-labels; you or a part-time helper correct them |
| Second rater | ₹0–18k | ₹0–12k (₹0 if a CRRI scientist) |
| GPU, hosting, extras | ₹7–33k | ₹7–33k |
| **Cash** | **₹0.65–1.5 lakh** | **₹0.4–1.8 lakh** |
| **All-in, with people's time** | **₹3.4–5.6 lakh** | **₹0.8–2.4 lakh** |

**What the numbers mean:**

- **The big saving is engineering salaries, not cash.** Cash can come out about the same, because agent usage replaces part of the annotator and advisor fees.
- **If you stop after P2** (lean demo): about 4.5 days of your time and ₹0.2–0.8 lakh cash, or **about ₹0.4–1.1 lakh all-in**.
- **The timeline does not shrink.** Agents write code faster, but the waits stay fixed: the raters' dates, Mapillary's reply and GPU training time. Your review time becomes the bottleneck.

## 1.3 What must stay human, and why

| Task | Why an agent cannot do it |
|---|---|
| **Expert ratings used for validation** (task 4.1) | If an AI rates the AI, the test is circular, and a CRRI scientist will reject it. At least two qualified humans are needed. |
| **Test-set labels** (about 300 frames) | The test set is what accuracy is measured against. Machine labels there would measure the model against itself. |
| **Sign-off on rules, treatments and the labelling guide** | Credibility: a named pavement engineer must stand behind them. An agent drafts; the engineer checks and signs. |
| **Accounts, emails, payments, talking to CRRI** | Outward-facing actions are yours. Agents draft; you send. |
| **Gate decisions and reviewing agent work** | Agents make mistakes. You read every change before it is merged, and you make the call at each gate. |

**Who the engineer can be:** one engineer, 2–3 days in total. Ask CRRI first: a CRRI scientist who signs off and rates costs nothing, and it gets CRRI involved. Otherwise, a retired PWD engineer or an academic, paid by the day.

## 1.4 How to run the agents at low cost

1. **One agent per task.** Open Claude Code inside the `rams-proto` folder (the agents load only there), then ask for example: *"Use the rams-data-engineer agent for task 1.1 in rams_open_data_phase_plan.md."*
2. **Handoff notes instead of re-reading.**
   - Every agent ends by writing `handoffs/<task-id>.md`: what it did, the files, how to test, open issues.
   - The next agent reads only the notes it depends on.
   - Re-reading the whole project on every task is where agent cost goes.
3. **Cheapest model that can do the job.**
   - Sonnet for routine building.
   - Opus only for design, science and pavement drafts: tasks 1.8, 3.2, 3.6 and 4.2, and the pavement drafts.
4. **The reviewer agent runs at gates, not after every task.**
5. **No two agents work on the same files at once.**
6. **Check usage after each task, and keep a short cost log** (task, agent, approximate cost). If a task costs far more than its estimate, stop and split it.
7. **What agents never do:** send anything, create accounts, buy anything, push to `main`, or touch test labels and expert ratings. These rules are written into every agent file.

---

# 2. Phase 0: Setup and go/no-go

**Dates:** Wed 9 – Fri 11 December 2026 (3 days).

**Goal:** before building anything, prove three things:

- the open images exist in Delhi;
- they are recent enough;
- we are allowed to use them.

## Tasks

| # | Task | Owner | Effort | Depends on |
|---|---|---|---|---|
| 0.1 | Register a Mapillary app. Create a server token for ingestion and a client token restricted to our domain | YOU | 0.5 h | n/a |
| 0.2 | Write the coverage audit (main plan Appendices A and B) and run it on D1 (central New Delhi), D2 (south Delhi corridors) and D3 (best corridor in Gurugram, Noida, Haryana or UP). Include a **histogram of image dates** | TL | 1.5 d | 0.1 |
| 0.3 | Emails to Mapillary (Section 12 use; offline still frames) and to the RDD2022 and BharatPotHole authors (licences); a licence tracker. `rams-writer` drafts; you send | BD, YOU | 0.5 d | n/a |
| 0.4 | Download RDD2022 India, check its labels, set up CVAT | ML | 1 d | n/a |
| 0.5 | Count OpenStreetMap `smoothness` and `surface` tags in Delhi | TL | 0.25 d | n/a |
| 0.6 | Set up the repo, Docker Compose, PostGIS and CI. Copy the rules file from the field plan. Add the IRC:82 golden test | ML | 1 d | n/a |
| 0.7 | Find one pavement engineer for 2–3 days (sign-off and rating); ask CRRI for a scientist to rate. Send the six requests to CRRI (main plan Section 16.1). `rams-writer` drafts; you send | YOU | 0.5 d | n/a |
| 0.8 | Decide on Track H (home-city field truth): yes or no, and which city | All | 0.25 d | 0.2 |

## Deliverables

1. **Coverage report:**
   - km by grade (A, B, C) for each candidate zone;
   - a histogram of image dates;
   - a coverage map.
2. **Zone decision note:** which zones are in, and why (one page).
3. **Licence tracker:** for each source, its licence, status, contact and the date we asked.
4. A **repo skeleton** with CI passing, including the IRC:82 golden test (inputs 9, 8, 0, 0.09, 5, 4, 9 give 1.3, Fair).

## Exit gate G0 (Fri 11 Dec)

| Check | Pass |
|---|---|
| Recent coverage | **At least 40 km** of grade A or B sections across the chosen zones |
| Damage to show | At least one chosen zone is expected to have worse roads than central New Delhi |
| Legal | No refusal from Mapillary (no reply yet is fine for a private demo) |

**If G0 fails:**

1. Extend the image age limit to 36 months, and mark those sections "older imagery".
2. If it still fails, add D3, or the home city (Track H), as the zone where damage is shown. Delhi then stays as the "coverage and honesty" story.
3. If even that fails, **stop and rethink** before spending on GPU time and the engineer.

---

# 3. Phase 1: Foundation

**Dates:** Mon 14 – Fri 18 December 2026.

**Goal:**

- every chosen image is tied to the right 100 m section and direction;
- a first AI model is trained;
- labelling has started.

## Tasks

| # | Task | Owner | Effort | Depends on |
|---|---|---|---|---|
| 1.1 | Load OpenStreetMap roads (Geofabrik extract). Build links, 100 m sections and 5 m stations, in metres (EPSG:32643) | TL | 1.5 d | G0 |
| 1.2 | Ingest image metadata for the chosen zones. Select frames (main plan Section 5.5). Render flat views from 360° images | TL | 1.5 d | 1.1 |
| 1.3 | Check the image-to-road match on 100 hand-picked images | TL | 0.5 d | 1.2 |
| 1.4 | Asset layer from Mapillary map features (signs, lights, manholes) | TL | 0.5 d | 0.1 |
| 1.5 | `rams-pavement-analyst` drafts the labelling guide; the engineer reviews and signs it off | PA, Engineer | agent 0.5 d; engineer 0.5 d | n/a |
| 1.6 | Pick the first 800 frames (40% likely damage, 30% random, 30% worst corridors). The agent pre-labels them; you or a part-time helper correct them in CVAT | AN, YOU | agent 0.5 d; human 1–2 d | 1.2, 1.5 |
| 1.7 | Train the first model on RDD India: an RF-DETR **detection** model, because RDD has boxes only (main plan Section 7.2). Get the hold-out sanity score (V2). Optional: SAM 2.1 masks for potholes only, checked by a person | ML | 2 d | 0.4 |
| 1.8 | Test a metric ground plane from Mapillary's 3D data on 10 sequences. Decide the area method (main plan Section 7.6) | ML | 1 d | 1.2 |
| 1.9 | Front-end skeleton: coverage screen on PMTiles, Mapillary attribution and the "Prototype" watermark | TL | 1 d | 1.1 |

## Deliverables

1. **Data tables:** the section table, frame picks with reasons, and coverage grades for every section.
2. **Coverage screen** on a private link.
3. **First model** with its RDD hold-out score.
4. **Area-method note:**
   - Does the 3D ground plane work?
   - On what share of sequences?
   - Is the fallback ordinal only?
5. **Labelling** under way: 800 frames queued.

## Exit gate G1 (Fri 18 Dec)

| Check | Pass |
|---|---|
| Image-to-road match | **At least 95%** of 100 hand-checked images on the right road and direction |
| First model | Runs end to end on Delhi frames; the RDD hold-out F1 is reported (target 0.50 or more, but not blocking) |
| Licence hygiene | No image stored after inference; the attribution component appears on every map view |

**If G1 fails:**

- **Matching below 95%:** tighten the heading tolerance from 30° to 20°, and drop sequences with a poor 3D fit.
- **Still failing:** limit the demo to the best-matched corridors, and say so.

---

# 4. Phase 2: First results (lean demo)

**Dates:** Mon 21 – Thu 24 December 2026 (25 December is a holiday).

**Goal:** a first full chain on a live map:

1. image;
2. AI detection;
3. section numbers;
4. condition map;
5. rule trace.

## Tasks

| # | Task | Owner | Effort | Depends on |
|---|---|---|---|---|
| 2.1 | Run the first model on all chosen frames; delete the images afterwards | ML | 1 d | 1.7 |
| 2.2 | Ground projection (method from 1.8) and merging of duplicate detections | ML | 1.5 d | 2.1 |
| 2.3 | Section totals and data-quality grades | TL | 1 d | 2.2 |
| 2.4 | IRC:82 bounds and URCI from the rules file, with tests | TL | 0.5 d | 2.3 |
| 2.5 | Release tooling: PMTiles, JSON per section, manifest with checksums | TL | 1 d | 2.4 |
| 2.6 | Condition map and section drawer with MapillaryJS overlays | FE | 2 d | 2.5 |
| 2.7 | Asset screen | FE | 0.5 d | 1.4 |
| 2.8 | Simple work list (treatment type, no costs yet) | TL | 0.5 d | 2.4 |
| 2.9 | The pavement engineer reviews 30 sections on the map and lists problems | Engineer | 0.5 d | 2.6 |

## Deliverables

1. **Milestone M1:** the lean online demo on a private link (release `r2026-12-24`).
2. An **issue list** from the advisor and 1–2 friendly reviewers.
3. **Counts per zone:** km by URCI band and potholes found. This checks the "too few defects" risk.

## Exit check M1 (Thu 24 Dec)

| Check | Pass |
|---|---|
| Traceability | Every section links back to its images, model version and rules version |
| Attribution and watermark | On every view |
| Speed | First map in under 3 seconds on a normal connection |
| Defects visible | At least one zone shows a real spread of Good, Fair and Poor |

**Stopping point:** if the project pauses here, M1 is a complete, honest, smaller demo. It shows coverage, a condition map with traced numbers, assets and a work list, all clearly marked "first model, not yet validated".

---

# 5. Phase 3: Improve (holiday week)

**Dates:** Mon 28 – Thu 31 December 2026. The team works at about 60%.

**Goal:**

- a model tuned on Delhi images;
- the dust-risk layer;
- **validation targets fixed before any test is scored.**

## Tasks

| # | Task | Owner | Effort | Depends on |
|---|---|---|---|---|
| 3.1 | Training labels reach 1,500–2,500 frames: object polygons plus coarse area polygons (main plan Section 7.3). Agent pre-labels plus human correction; 10% double-checked. **About 300 test frames are labelled by humans only** | AN, YOU | agent 1 d; human 2–3 d | 1.6 |
| 3.2 | Model v1 on Delhi labels: fine-tune Model A (RF-DETR segmentation) and train Model B (DINOv2 area model, EoMT against the DPT baseline). Calibrate confidence scores (main plan Section 7.4) | ML | 2.5 d | 3.1 |
| 3.3 | Sentinel-2 bare-soil layer and ESA WorldCover base layer | TL | 1 d | 1.1 |
| 3.4 | Digitise the CAQM-flagged stretches, with source links | TL | 0.5 d | n/a |
| 3.5 | DPI-open ranking, with a test that more dust can never lower the score | TL | 0.5 d | 3.3, 3.4 |
| 3.6 | `rams-validator` writes `validation/prereg.md` (targets V1–V10); the engineer and you approve; **commit it** | SCI, YOU | 0.5 d | n/a |
| 3.7 | Build the expert rating portal; sample 96 tasks per rater (main plan Section 9.2) | FE, TL | 1 d | 2.5 |

## Deliverables

1. **Model v1**, with per-class scores on the validation set only. The test set stays untouched.
2. **Dust layer:** DPI-open percentiles, bare soil, CAQM stretches, air-quality stations.
3. **The git commit** of `prereg.md`, with its date.
4. **The rating portal**, live and tested with one practice rating.

## Exit check (Thu 31 Dec)

| Check | Pass |
|---|---|
| Targets fixed first | The `prereg.md` commit is earlier than any test-set result (checked from git history) |
| Portal | Works on a laptop and a phone; ratings are saved and backed up |
| Raters | Booked for Mon 4 – Wed 6 January |

**If something slips:** the dust layer can move into P4. The `prereg.md` commit and the portal **cannot slip**, because P4 depends on them.

---

# 6. Phase 4: Validate and decide

**Dates:** Mon 4 – Fri 8 January 2027.

**Goal:**

- measure accuracy against blind expert ratings;
- complete the decision chain: treatment, cost, ranking and budget.

## Tasks

| # | Task | Owner | Effort | Depends on |
|---|---|---|---|---|
| 4.1 | Expert ratings, Mon–Wed, **by humans only**: the pavement engineer and a CRRI scientist (a third rater if possible) | Engineer, R2 | 2–3 h each | 3.7 |
| 4.2 | Run tests V1–V9: bootstrap intervals clustered by corridor, kappa, ICC, Bland–Altman, test-retest | SCI | 2 d | 4.1, 3.2 |
| 4.3 | **Gate G2 decision** (Thu 7 Jan) | All | 0.25 d | 4.2 |
| 4.4 | `rams-pavement-analyst` drafts treatment rules v0 and looks up DSR 2023 rates ("rate pending" where not confirmed); the engineer signs off | PA, Engineer | 1 d | n/a |
| 4.5 | Ranking, budget slider, three scenarios, CSV and PDF exports per agency | TL, FE | 1.5 d + 1 d | 4.4 |
| 4.6 | Method Lab screen: scores, agreement, test-retest, failure gallery | FE | 1.5 d | 4.2 |
| 4.7 | NSV import stub, tested on a made-up file in the NSV format | TL | 0.5 d | n/a |
| 4.8 | Optional Track H: one day driving and one day on site in the home city (main plan Section 9.4) | ML + local engineer | 2 d | 0.8 |

## Deliverables

1. **Validation report** (2–4 pages):
   - every target from `prereg.md` with its result;
   - targets missed, stated plainly;
   - the human-to-human ceiling.
2. **Work-plan screen**, with budget slider and exports.
3. **Method Lab** screen.
4. **NSV import stub.**
5. **Track H data**, if run: site ratings, tape measurements, and the image-to-site gap.

## Exit gate G2 (Thu 7 Jan)

| Section-level agreement with experts (weighted kappa) | How we present it at the demo |
|---|---|
| 0.6 or more | "Screening tool with good agreement with expert ratings" |
| 0.4 to 0.6 | "Screening tool; flags sections for engineer review" |
| Below 0.4 | "Assistive tool only"; lead with the decision chain and the review queue, not with accuracy |

**Other checks:**

- Golden tests pass.
- Rebuilding a release gives identical checksums.
- Any AI class with F1 below 0.30 is dropped from the indices.

---

# 7. Phase 5: Showcase

**Dates:** Mon 11 – Fri 15 January 2027.

**Goal:** a demo that cannot fail, and a follow-up that keeps CRRI engaged.

## Tasks

| # | Task | Owner | Effort | Depends on |
|---|---|---|---|---|
| 5.1 | Polish, performance (Lighthouse 85 or more), accessibility, Playwright smoke tests on all screens | FE | 2 d | P4 |
| 5.2 | Licence tests in CI; "Data and licences" page | TL | 0.5 d | n/a |
| 5.3 | Rehearse the 20-minute script twice; prepare answers (main plan Section 11) | All | 1 d | 5.1 |
| 5.4 | Record the 8-minute backup video | TL | 0.5 d | 5.1 |
| 5.5 | **Freeze the release, Wed 13 Jan.** Build the offline copy on a laptop | TL | 0.5 d | 5.1 |
| 5.6 | **Dry run, Thu 14 Jan**, with someone outside the team, on a slow connection | All | 0.5 d | 5.5 |
| 5.7 | **Demo, Fri 15 Jan.** Same day: send the link (valid 14 days), a one-page summary and a feedback form | All, BD | 0.5 d | 5.6 |

## Deliverables

1. **Milestone M2:** the online showcase (release `r2027-01-13`).
2. **Backup video** and offline copy.
3. **One-page summary** and **feedback form.**
4. A **question log** from the demo, added to the open items.

## Exit check (Fri 15 Jan)

| Check | Pass |
|---|---|
| Demo | Delivered on the frozen release; backups were ready |
| Follow-up | Summary and link sent the same day |
| Next step | A clear answer from CRRI on the pilot data overlap (P6), or a date to decide |
| Privacy | Access revoked after 14 days; reviewer emails deleted after 30 days |

---

# 8. After the prototype (outline)

These phases depend on CRRI's response. Durations are [Guessing].

## P6. CRRI data join (4–6 weeks after CRRI shares data)

- **Input:** CRRI survey-vehicle output for 5–10 km of Delhi roads that also have Mapillary coverage.
- **Work:**
  - turn the NSV stub into a real adapter;
  - compare our AI's distress against measured distress and rut data on the same sections;
  - recalibrate the URCI anchors.
- **Output:** a joint comparison report, which is the first piece of evidence a pilot would rest on.
- **Gate:** CRRI agrees to share data, and both sides agree on the comparison method.

## P7. Field pilot (per `rams_prototype_plan.md` and `rams_solution_plan.md`)

- Our own camera and phone in a car, over 50–100 km, with an agency user.
- CRRI's survey vehicle as the reference on arterials.
- The software from this prototype carries over unchanged, apart from the data-input stage.

## P8. Programme (per `rams_solution_plan.md`)

- The four-tier data strategy across the partner states (Haryana, UP, MCD).
- Mapillary stays as the free "Tier 0" layer wherever there is no fresh survey.

---

# 9. Critical path and dependencies

**Critical path:** any delay here moves the demo date.

1. G0 coverage →
2. sections and frames (1.1–1.3) →
3. first-model inference (2.1) →
4. projection and aggregates (2.2–2.3) →
5. release tooling (2.5) →
6. labels to 1,500 or more (3.1) →
7. model v1 (3.2) →
8. `prereg.md` committed (3.6) →
9. expert ratings (4.1) →
10. validation (4.2) →
11. Method Lab (4.6) →
12. freeze (5.5) →
13. demo (5.7).

**Outside dependencies:**

| Dependency | Needed by | Blocking? | Fallback |
|---|---|---|---|
| Mapillary reply on Section 12 | P5 | Not for a private demo | Keep it private as an evaluation; store no images |
| RDD2022 licence reply | P5 | Not for a research prototype; yes for commercial use | Release only the model lineage trained on our own Delhi labels (main plan Section 7.2) |
| Roboflow statement on RF-DETR's Objects365 pretraining | Before any commercial use | Not for a research prototype | A model trained only on our data (main plan Section 7.4) |
| Pavement engineer available (2–3 days) | P1–P4 | **Yes** | Ask the CRRI scientist to sign off too; book a backup engineer in P0 |
| Raters on Jan 4–6 | P4 | **Yes** | A paid third rater; the portal works at any time |
| CRRI scientist as rater | P4 | No | Another engineer; CRRI is invited to rate later |
| CRRI survey-vehicle data | P6 | Only for P6 | n/a |

---

# 10. Decision points

| When | Decision | Who decides | Options |
|---|---|---|---|
| Fri 11 Dec (G0) | Go, change zones, or stop | TL, BD | Go with D1 and D2 / add D3 or H / stop before spending |
| Fri 18 Dec (G1) | Corridors to keep | TL | All / best-matched only |
| Thu 24 Dec (M1) | Continue to M2, or pause with the lean demo | BD | Continue / pause / show M1 to CRRI early |
| Thu 31 Dec | Track H on or off | ML, BD | On (2 days in P4) / off |
| Thu 7 Jan (G2) | How to frame accuracy | All | Screening (good) / screening / assistive only |
| Thu 14 Jan (dry run) | Live or recorded demo | TL | Live / live with video standby / video only |
