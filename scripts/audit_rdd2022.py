"""Audit RDD2022 India labels (Pascal VOC XML). Usage: python -I audit_rdd2022.py DATA_DIR OUT_JSON"""
import sys, json, collections, glob, os
import xml.etree.ElementTree as ET

root, out = sys.argv[1], sys.argv[2]
imgs = sorted(glob.glob(os.path.join(root, "**", "train", "images", "*.jpg"), recursive=True))
test_imgs = sorted(glob.glob(os.path.join(root, "**", "test", "images", "*.jpg"), recursive=True))
xmls = sorted(glob.glob(os.path.join(root, "**", "train", "annotations", "xmls", "*.xml"), recursive=True))
stem = lambda p: os.path.splitext(os.path.basename(p))[0]
img_s, xml_s = {stem(p) for p in imgs}, {stem(p) for p in xmls}
box = collections.Counter(); img_with = collections.defaultdict(set)
broken, empty, bad_box, size_mismatch = [], [], [], []
sizes = collections.Counter(); per_img = collections.Counter(); wh = []
for p in xmls:
    try: r = ET.parse(p).getroot()
    except ET.ParseError as e: broken.append(stem(p)); continue
    objs = r.findall("object")
    sz = r.find("size")
    W = int(sz.findtext("width", 0)) if sz is not None else 0; H = int(sz.findtext("height", 0)) if sz is not None else 0
    sizes[(W, H)] += 1
    if not objs: empty.append(stem(p))
    per_img[len(objs)] += 1
    for o in objs:
        n = (o.findtext("name") or "").strip()
        box[n] += 1; img_with[n].add(stem(p))
        b = o.find("bndbox")
        try:
            x0, y0, x1, y1 = [float(b.findtext(k)) for k in ("xmin", "ymin", "xmax", "ymax")]
            if not (0 <= x0 < x1 <= W and 0 <= y0 < y1 <= H): bad_box.append((stem(p), n, x0, y0, x1, y1, W, H))
        except Exception: bad_box.append((stem(p), n, "unparseable"))
res = {
    "train_images": len(imgs), "test_images": len(test_imgs), "xml_files": len(xmls),
    "images_without_xml": sorted(img_s - xml_s)[:20], "n_images_without_xml": len(img_s - xml_s),
    "xml_without_image": sorted(xml_s - img_s)[:20], "n_xml_without_image": len(xml_s - img_s),
    "broken_xml": broken, "xml_with_zero_objects": len(empty), "xml_with_zero_objects_examples": empty[:10],
    "boxes_per_class": dict(box), "images_per_class": {k: len(v) for k, v in img_with.items()},
    "total_boxes": sum(box.values()), "boxes_per_image_hist": dict(sorted(per_img.items())),
    "image_sizes_in_xml": {f"{w}x{h}": c for (w, h), c in sizes.items()},
    "n_bad_boxes": len(bad_box), "bad_box_examples": bad_box[:10],
}
json.dump(res, open(out, "w"), indent=1)
print(json.dumps(res, indent=1))
