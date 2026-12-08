# G0: PASS WITH CONDITIONS

Review date 2026-12-08. Reviewer did not change project files. Labels: [Certain] checked here, [Likely], [Guessing].

| # | Check | Result | Evidence |
|---|---|---|---|
| 1a | >= 40 km grade A/B, D1+D2+D3-Gurugram | PASS | 53.5 km main network, 24 mo [Certain] (see 3) |
| 1b | A zone worse than central Delhi | PASS (expectation only) | Reasoning partly weak, see below |
| 1c | Legal: no Mapillary refusal | CONDITIONAL | Email not sent; see below |
| 2 | Deliverables | PASS | Report, map, histogram, note, tracker, skeleton; `python -m pytest -q` on main: 4 passed |
| 2b | IRC:82 golden test | PASS | tests/golden/test_irc82_golden.py:3,16-17 asserts 1.3, Fair; passes |
| 3 | Numbers match | PASS | note = report; 53.5 re-derived |
| 4a | No Mapillary pixels stored | PASS | no jpg/jpeg outside data/raw/rdd2022; data/raw/mapillary holds only .jsonl/.meta.json |
| 4b | No token in files or history | PASS | `git log -p --all` count of `MLY|` = 0 (5 commits); tracked-tree grep empty |
| 4c | .env gitignored | PASS | `git check-ignore -v .env` -> .gitignore:2; not tracked |
| 4d | No datasets committed | PASS | git ls-files shows no data/, .jsonl, .pkl |
| 5 | Reproducible | PARTIAL | See below |
| - | Gate-wide extras | see below | CI unrun, uncommitted files |

## 1. Gate table
- Coverage [Certain]: A 27.5 + B 26.0 = 53.5 km (D1 34.8, D2 5.8, D3-Gurugram 12.9). Margin 13.5 km. Fragile dependencies: D1 is 68% one Feb 2026 campaign; the 10 deg sun limit is a guess. Without D1 the gate fails (D2 + Gurugram = 18.7 km). The report shows the sun limit can only raise D1 (56.5 km with no test), so the guess is conservative. Grade A "good SfM fit" is not checked, so A may be overstated, but B still counts and the A+B total is unaffected by that.
- Worse roads [Likely]: sound as a plausible contrast, honestly labelled "expectation, not a measurement". Weak points: D2 reasoning (81% residential vs 71%) is a weak proxy, Gurugram "press reports" is [Guessing] and unchecked, and the note drops that label. Also, the note says the Gurugram roads are "plausibly worse" without evidence. Acceptable for G0 because the plan wording is "expected"; the real test is task 1.x validation.
- Legal: "not asked yet" meets the letter of the gate. The plan text says "no reply yet is fine for a private demo", so no reply is explicitly allowed. It does not meet the spirit: there is no evidence either way, and the zone note's "Pass [Certain]" overstates it. Recommended: mark it "Pass (not asked)", not "Certain"; send the Mapillary email (drafts/0.3_mapillary.md) before 11 Dec or at least before Phase 1 spending; keep the demo private and invite-only; keep the offline-frame question separate; do not publish Mapillary-derived frames. Also note the drafts' claim "not a paid service" was kept by the owner but is unverified.

## 3. Numbers
- Zone note table equals report rows: D1 24.5/10.3/371.9/34.8, D2 3.0/2.8/347.4/5.8, D3 0.0/12.9/464.9/12.9 [Certain].
- Totals 27.5, 26.0, 1184.2, 53.5 are the sums of those rows [Certain].
- 36-month gain in chosen zones 0.6 (D2 6.4 vs 5.8) and 1.8 with Noida (0.6 + 1.2) [Certain].
- Re-derived from audit/coverage/out/*.pkl with summarise.py's km logic: D1 A 24.53 B 10.30; D2 A 3.02 B 2.75; Gurugram B 12.93; total 53.54 km [Certain]. This checks the arithmetic from the cached grades, not the Mapillary crawl (needs the token; not re-run).

## 5. Reproducibility
- Scripts exist (crawl, fetch_roads_d3, grade, summarise, sensitivity) and README steps are in report.md. Re-run needs an uncommitted venv, MAPILLARY_TOKEN and the raw data (not committed). Mapillary data changes daily, so a re-run gives different numbers; the raw .jsonl are not versioned or hashed, so the 53.5 km cannot be exactly reproduced elsewhere. [Certain]
- Thresholds are mostly in rules/open-v0.1.yaml (sun 10, quality 0.5, ages, heading, view, g0_min_km 40) and grade.py reads them. Hard-coded outside the rules file: audit date ASOF (grade.py:20); zone boxes and road paths (grade.py:~25-29, and in the report); the D1/D2 28.57 N clip; summarise.py 12/24/36-month lines in the histogram; "best direction" and sensitivity variants; the 0.5 two-direction weight (summarise.py:23). Recommend moving zones, ASOF and the clip into the rules/config.
- No unit tests for grade.py (handoff 0.2). Rules file open-v0.1.yaml is not covered by tests/test_rules.py.

## 6. Issues, worst first
Blocking for Phase 1: none outright. Conditions:
1. Mapillary email not sent. Owner should send before spending on GPU or the engineer, and the note's legal row should be worded "not asked" rather than [Certain] pass.
2. Owner approves/commits the uncommitted files before Phase 1 starts: .gitignore, human_tasks.md, drafts/ (licence tracker and emails), handoffs/0.2-note.md. Right now the zone note and licence tracker (deliverables) are not in git on main [Certain, git status].
3. The sun >= 10 deg rule is a guess, but the owner decided to keep it on 2026-12-08; record it as a decision, not a plan value.

Non-blocking:
4. CI has never run (no remote; handoff 0.6). Tests pass locally only.
5. D1 grade A decays to B from about 8 Feb 2027 and to C from Feb 2028; coverage must be re-run before the release.
6. D3 only audited Gurugram and Noida; other corridors not checked.
7. Licence tracker: all rows "not asked", every contact blank, licences unchecked (no web access); RDD2022 and BharatPotHole licences unknown, which matters for training in Phase 1 (task 1.x). Row 1 mixes "Certain" and "Guessing" in one cell.
8. figures/*.png and audit/coverage/*.png are tracked. File names suggest maps, not image pixels, but I did not open them. Check once to be sure.
9. prereg.md does not exist yet (no validation/ dir). That is fine at G0, since no test-set result exists. The 0.4 handoff reminds agents not to tune on the India test folder; keep it that way.
10. Field plan says a perfect road scores "about 2.4"; the code gives 2.46 (handoff 0.6). Fix plan text. Shoving and patching have no urban thresholds.
11. Report limitations: Mapillary bbox search completeness not verified; OSM double counts on flyovers; quality_score null treated ineligible (0% effect).
12. The tracker's "Decisions made" lists the Mapillary-draft claim "not a paid service" kept as is; unverified.
13. I could not run a separate grep for "MAPILLARY_TOKEN" in the tree (the sandbox refused the command), so token hygiene rests on the `MLY|` history search (0 hits) and a working-tree search (empty). Owner can run: `git grep -n 'MLY|' $(git rev-list --all)`.

## What the owner must do before Fri 11 Dec
- Send (or consciously defer) the Mapillary email; reword the legal row.
- Review and commit the drafts, tracker, zone note and .gitignore change.
- Confirm zones D1+D2+D3-Gurugram (task 0.8) and the 10 deg sun limit.
