# RDD2022 India: source, licence and label audit (task 0.4)

## Source [Certain unless marked]
- Dataset: RDD2022, CRDDC'2022 (Arya, Maeda, Sekimoto, Omata, Ghosh, Toshniwal et al.). Paper: arXiv 2209.08538.
- URL: https://figshare.com/articles/dataset/RDD2022_-_The_multi-national_Road_Damage_Dataset_released_through_CRDDC_2022/21431547 (DOI 10.6084/m9.figshare.21431547.v1)
- Version: v1 (the only one), published 2022-10-29, last modified 2023-05-30 (figshare API).
- Downloaded: 2026-12-08. Only `RDD2022/India.zip` (527 MB) was pulled from the 13.3 GB outer zip using HTTP range reads (`scripts/fetch_rdd2022_india.py`). The outer zip holds one zip per country. India.zip sha256 `28eab0aa85638855e1907e63b175be2305a0accd018c54603037d3fb8cab963a`; the zip was deleted after extraction. Extracted size 672 MB in `data/raw/rdd2022/India/` (gitignored).
- Licence as stated at the source: the figshare `license` field is empty (`{"value": null, "name": null, "url": null}`) and the description states no licence. The description says municipalities, road agencies and researchers "may utilize" the dataset and models trained on it. No licence text exists to quote. Treat as unconfirmed. Use for research pre-training only; do not redistribute; emails to the authors are task 0.3.

## Label audit (`label_audit.json`, script `scripts/audit_rdd2022.py`)
India has `train` (images + Pascal VOC XML) and `test` (images only, **no labels**: the CRDDC test set is unlabelled).

| Item | Result | Plan says |
|---|---|---|
| Train images | 7,706 | 9,665 = train 7,706 + test 1,959 |
| Test images | 1,959, unlabelled | |
| Image / XML pairing | 7,706 / 7,706, none unmatched | |
| Broken XML | 0 | |
| XML with zero boxes | 3,921 (51%) | |
| Bad boxes (outside image, zero area) | 0 | |
| Image size | all 720x720 (JPEG and XML agree) | plan says 960x720: wrong |

Boxes per class (images containing it):

| Class | Meaning | Boxes | Images | Plan |
|---|---|---|---|---|
| D40 | pothole | 3,187 | 1,530 | 3,187 matches |
| D20 | alligator crack | 2,021 | 1,758 | 2,021 matches |
| D00 | longitudinal crack | 1,555 | 1,109 | 1,555 matches |
| D10 | transverse crack | 68 | 60 | 68 matches |
| D44 | undocumented in label_map (likely white-line blur, as RDD2020) [Likely] | 1,062 | 869 | not in plan |
| D01 | likely longitudinal construction joint [Likely] | 179 | 118 | not in plan |
| D43 | likely crosswalk blur [Likely] | 57 | 57 | not in plan |
| D11 | likely lateral construction joint [Likely] | 45 | 36 | not in plan |
| D50 | likely utility hole [Likely] | 28 | 28 | not in plan |
| D0w0 | typo, 1 box in `India_006389.xml` | 1 | 1 | |
| Total | | 8,203 | | |

Findings:
1. The four official classes (D00, D10, D20, D40) match the plan's counts exactly. The task text's "9,665 images" is train plus the unlabelled test; only 7,706 are usable for training. Of these, 51% have no boxes (treat as negatives only after a spot check).
2. The shipped `label_map.pbtxt` lists only D00, D10, D20, D40, but the India XMLs also carry D01, D11, D43, D44, D50 and a typo `D0w0`. A training loader must map explicitly: keep the four, drop or ignore the rest. D44 (1,062) is common; dropping those boxes leaves the images partly unlabelled but they are not damage classes we use.
3. Boxes only. RF-DETR segmentation needs masks, so masks come from our own labelling (CVAT) or SAM-style conversion (later task).
4. Transverse cracks are 68, as the plan notes, so linear cracks are merged.
