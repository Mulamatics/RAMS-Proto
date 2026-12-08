# Human tasks and decisions

The owner does or decides everything in this file. Agents never do these things.

- When an agent needs you, it adds an item under "Waiting on you now".
- Tick each item when it is done.
- Task numbers refer to `rams_open_data_phase_plan.md`.

## Waiting on you now

- [ ] **0.1 Mapillary token.** Register an app at the Mapillary developer dashboard. Put the token in `rams-proto/.env` as `MAPILLARY_TOKEN=...` and never commit it. This blocks the coverage audit (0.2).
- [ ] **GitHub repo.** Create an empty private repo for `rams-proto` and give Claude the URL. Agents push only to task branches, never to `main`.
- [ ] **Drafts to send.** Read each draft in `drafts/`, add the contact address and names, and send. Ready now (tasks 0.3 and 0.7):
  - `0.3_mapillary.md`
  - `0.3_rdd2022_authors.md`
  - `0.3_bharatpothole_authors.md`
  - `0.3_licence_tracker.md` (fill in status, contact and date as you go)
  - `0.7_crri_requests.md`
  - `0.7_pavement_engineer.md` (add the day rate)
  - More will appear here as other tasks finish.

## Every day

- [ ] Read the new notes in `handoffs/` and approve or reject each agent's changes before they are merged.
- [ ] Add each task to the cost log: task, agent, rough cost. If a task costs far more than its estimate, stop it.

## Phase 0: Wed 9 – Fri 11 Dec 2026

- [ ] 0.1 Mapillary token (see above).
- [ ] 0.3 Send the emails to Mapillary, the RDD2022 authors and the BharatPotHole authors.
- [ ] 0.7 Send CRRI the six requests, including a scientist to act as second rater (R2) on 4–6 Jan.
- [ ] 0.7 **Book one pavement engineer for 2–3 days**, plus a backup. Days needed:
  - ½ day in 14–18 Dec to sign off the labelling guide;
  - ½ day in 21–24 Dec to review 30 sections;
  - 1–2 days on 4–8 Jan for ratings and sign-off.
- [ ] **Decision, Thu 10 Dec:** Track H (home-city field truth), yes or no, and which city. Make it once the coverage report is in.
- [ ] **Decision, Fri 11 Dec, Gate G0:** go, change zones or stop. Read the `rams-reviewer` report first, then approve the zone decision note.
- [ ] Before Mon 14 Dec, set up these accounts and payments:
  - a rented GPU for training;
  - hosting and a domain for the private link;
  - a Mapillary client token limited to that domain.

## Phase 1: Mon 14 – Fri 18 Dec

- [ ] 1.5 The engineer reviews and signs off the labelling guide.
- [ ] 1.6 Correct about 800 machine-labelled frames in CVAT (1–2 days). **Decision:** do it yourself, or pay a part-time helper.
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
- [ ] **Decision, Thu 31 Dec:** Track H on or off.

## Phase 4: Mon 4 – Fri 8 Jan 2027

- [ ] 4.1 The engineer and R2 rate the sections blind (2–3 hours each).
- [ ] 4.4 The engineer signs off the treatment rules and the DSR rates.
- [ ] 4.8 If Track H is on, spend 2 days in the home city with a local engineer. Arrange and pay for the car and the kit.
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
