# Human tasks and decisions

The owner does or decides everything in this file. Agents never do these things.

- When an agent needs you, it adds an item under "Waiting on you now".
- Tick each item when it is done.
- Task numbers refer to `rams_open_data_phase_plan.md`.

## Waiting on you now

- [ ] **1.3 Gate G1 hand check and corridor decision.** Open `audit/match_check/review.html` in a browser, answer the 100 images (keys 1–4), click Export CSV, then run `python -m rams.mapillary.match_check score <csv> owner`. My own pass gives 90/100 (G1 needs 95). All 10 misses are flyovers, underpasses or slip roads; on ordinary roads it is 71/71. Decide whether to leave those out of the demo (about 44.5 km of grade A/B would remain). Details: `handoffs/1.3.md`.

- [x] **1.1 Docker access on this machine.** Granted on 2026-12-11; PostGIS started and the network load ran and was checked.

- [x] **Disk space.** Docker cleared on 2026-12-08; 45 GB is free now.
- [x] **0.4 RDD2022 and CVAT:** merged into `main` on 2026-12-08.
- [ ] **0.4 CVAT admin account.** CVAT v2.84.0 is running at http://localhost:8080 but has no users. Choose a password and run: `cd /home/nishant-dixit/crri/cvat && docker exec -it cvat_server bash -ic 'python3 ~/manage.py createsuperuser'`. Then log in at http://localhost:8080.
- [ ] **Domain.** Tell Claude which domain you own; the demo will run on a subdomain of it, such as `rams.<domain>`. Needed by Fri 18 Dec.
- [ ] **Labelling helper.** Find a part-time helper to correct training labels, starting Mon 14 Dec (task 1.6). The job post is ready: `drafts/1.6_labelling_helper_post.md`.
- [ ] **Rent a GPU.** Open an hourly GPU account by Mon 14 Dec (task 1.7). Agents write the job scripts; you pay.
- [ ] **Cloudflare.** By Fri 18 Dec, turn on R2 in your Cloudflare account, create an API token for Pages and R2, and put it in `.env`. It is for task 1.9.
- [x] **0.1 Mapillary token:** saved in `.env` and tested on 2026-12-08. The coverage audit (0.2) is running.
- [x] **0.2 Zone choice:** D1 + D2 + D3-Gurugram (53.5 km of grade A or B). Coverage audit merged into `main` on 2026-12-08.
- [ ] **GitHub repo.** Create an empty private repo for `rams-proto` and give Claude the URL. Agents push only to task branches, never to `main`.
- [ ] **Drafts to send.** Read each draft in `drafts/`, add the contact address and names, and send. Ready now (tasks 0.3 and 0.7):
  - `0.3_mapillary.md`
  - `0.3_rdd2022_authors.md`
  - `0.3_bharatpothole_authors.md`
  - `0.3_licence_tracker.md` (fill in status, contact and date as you go)
  - `0.7_crri_requests.md`
  - `0.7_pavement_engineer.md` (add the day rate)
  - `1.6_labelling_helper_post.md` (fill in pay and contact)
  - More will appear here as other tasks finish.
- [x] **0.6 repo skeleton:** merged into `main` on 2026-12-08.
- [x] **0.5 OSM tag report.** See `audit/osm_tags/report.md`. Finding: OSM `smoothness` covers only 0.8% of Delhi road km, almost all of it rated good, so it cannot be a condition reference. Merged into `main` on 2026-12-08.

## Decisions made

Made on 2026-12-08:

| Topic | Decision |
|---|---|
| Disk | Clear the Docker build cache and the unused images (done) |
| Merges | 0.5 and 0.6 merged into `main` |
| Pavement engineer | Ask CRRI for a scientist first, and line up a paid backup (retired PWD engineer or academic) at the same time |
| Draft claims | Keep both: "not a paid service" (Mapillary) and "we keep CRRI data private" (CRRI) |
| Labelling | A paid helper corrects the training labels. The owner hand-labels the 300 test frames and spot-checks 10% |
| GPU | Rent by the hour |
| Hosting | Cloudflare: Pages for the app, R2 for the map files |
| Domain | A subdomain of a domain the owner already has |
| Expert ratings (4.1) | The owner rates, with the engineer as the second rater. The validation report must say one rater is the developer. CRRI is invited to rate later through the portal |
| Track H | No |
| Zones (0.2) | D1 central New Delhi + D2 south Delhi + D3 Gurugram (Delhi–Gurugram Expressway, Golf Course Extension Road); Noida dropped |
| Daylight limit | Keep: only photos taken with the sun at least 10° above the horizon |
| Merges | 0.2 and 0.4 merged into `main` |
| Gate G0 | Approved 2026-12-08: zones D1 + D2 + Gurugram. The owner sends the Mapillary email before Fri 11 Dec |
| Agent runs | Claude starts each task once its inputs are ready, then reports. The owner still approves every merge, email and payment |
| Agent cost | Weekly summary only, every Friday |

## Every day

- [ ] Read the new notes in `handoffs/` and approve or reject each agent's changes before they are merged.
- [ ] Friday: read Claude's weekly cost summary.

## Phase 0: Wed 9 – Fri 11 Dec 2026

- [x] 0.1 Mapillary token (done 2026-12-08).
- [ ] 0.3 Send the emails to Mapillary (**by Fri 11 Dec**, a G0 condition), the RDD2022 authors and the BharatPotHole authors.
- [ ] 0.7 Send CRRI the six requests, including a scientist to act as second rater (R2) on 4–6 Jan.
- [ ] 0.7 **Book one pavement engineer for 2–3 days**, plus a backup. Days needed:
  - ½ day in 14–18 Dec to sign off the labelling guide;
  - ½ day in 21–24 Dec to review 30 sections;
  - 1–2 days on 4–8 Jan for ratings and sign-off.
- [x] **Track H:** no (decided 2026-12-08).
- [x] **Gate G0:** approved on 2026-12-08 (reviewer: PASS WITH CONDITIONS, see `handoffs/G0-review.md`). Phase 1 starts Mon 14 Dec.
- [ ] Before Mon 14 Dec, set up these accounts and payments:
  - a rented GPU for training;
  - hosting and a domain for the private link;
  - a Mapillary client token limited to that domain.

## Phase 1: Mon 14 – Fri 18 Dec

- [ ] 1.5 The engineer reviews and signs off the labelling guide.
- [ ] 0.6 The engineer checks the IRC:82 rating method in `rules/field-v0.yaml`.
  - Our method gives the code's overall worked-example result (1.3, Fair), but not the code's rating for each defect.
  - The worked example comes from IRC:82 Table 5.1 (highways), not urban Table 5.3.
  - See `handoffs/0.6.md`.
- [ ] 1.6 Correct about 800 machine-labelled frames in CVAT (1–2 days). Decided: a paid helper corrects; you spot-check.
- [ ] **Decision, Fri 18 Dec, Gate G1:** keep all corridors, or only the best-matched ones.

## Phase 2: Mon 21 – Thu 24 Dec

- [ ] 2.9 The engineer reviews 30 sections on the map (½ day).
- [ ] Ask 1–2 friendly reviewers to try the demo.
- [ ] **Decision, Thu 24 Dec, M1:** continue to M2, pause with the lean demo, or show M1 to CRRI early.

## Phase 3: Mon 28 – Thu 31 Dec

- [ ] 3.1 Correct more training labels until 1,500–2,500 frames are done. Double-check 10% of them.
- [ ] 3.1 **Label about 300 test frames by hand, with no machine pre-labels** (2–3 days). This is your biggest block of work.
- [ ] 3.6 Approve `validation/prereg.md` with the engineer, before any test result exists.
- [ ] 3.7 Do one practice rating on the rating portal.
- [ ] Confirm the raters for Mon 4 – Wed 6 Jan.

## Phase 4: Mon 4 – Fri 8 Jan 2027

- [ ] 4.1 You and the engineer rate the sections blind (2–3 hours each).
- [ ] 4.4 The engineer signs off the treatment rules and the DSR rates.
- [ ] **Decision, Thu 7 Jan, Gate G2:** how to present accuracy:
  - screening tool with good agreement;
  - screening tool;
  - assistive tool only.

## Phase 5: Mon 11 – Fri 15 Jan 2027

- [ ] Rehearse the 20-minute script twice.
- [ ] **Approve, Wed 13 Jan:** freeze the release.
- [ ] **Decision, Thu 14 Jan (dry run with an outsider):** live demo, live with the video on standby, or video only.
- [ ] Fri 15 Jan: give the demo. The same day, send the link (valid 14 days), the one-page summary and the feedback form.
- [ ] Get CRRI's answer on sharing survey-vehicle data (P6), or a date to decide.
- [ ] Fri 29 Jan: revoke demo access.
- [ ] Sun 14 Feb: delete the reviewers' emails.

## Note on who rates

You can do the label work and every decision yourself.

The expert ratings (4.1) and the engineer sign-offs need a qualified pavement engineer and a second rater. If you are not a pavement engineer and do them yourself, CRRI is likely to reject the validation [Likely].
