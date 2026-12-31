"""Reads text on a pilot map in overlapping tiles with RapidOCR; writes piloto/ocr/<map>.json
Each item: text, score, box centre and size in full-image pixels, angle.
Usage: <python with rapidocr> tools/ocr_tiles.py <map> [x0 y0 x1 y1] [--scale S]
"""
import json, os, sys, time
import cv2, numpy as np
from rapidocr_onnxruntime import RapidOCR
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
a = [x for x in sys.argv[1:]]
S = 1.0
if "--scale" in a:
    i = a.index("--scale"); S = float(a[i + 1]); del a[i:i + 2]
name = a[0]
im = cv2.imdecode(np.fromfile(f"{ROOT}/piloto/img/{name}.jpg", np.uint8), 1)
H, W = im.shape[:2]
x0, y0, x1, y1 = map(int, a[1:5]) if len(a) >= 5 else (0, 0, W, H)
T, O = int(1000 / S), int(250 / S)
ocr = RapidOCR(det_limit_side_len=1000, det_limit_type="max", text_score=0.4)
out, t0 = [], time.time()
for y in range(y0, y1, T - O):
    for x in range(x0, x1, T - O):
        c = im[y:min(y + T, y1), x:min(x + T, x1)]
        if min(c.shape[:2]) < 60:
            continue
        c = cv2.resize(c, None, fx=S, fy=S, interpolation=cv2.INTER_CUBIC if S > 1 else cv2.INTER_AREA)
        res, _ = ocr(c)
        for box, txt, sc in res or []:
            b = np.array(box) / S + [x, y]
            v = b[1] - b[0]
            out.append(dict(t=txt, s=round(float(sc), 3), x=round(float(b[:, 0].mean())), y=round(float(b[:, 1].mean())),
                            w=round(float(np.linalg.norm(v))), h=round(float(np.linalg.norm(b[3] - b[0]))),
                            ang=round(float(np.degrees(np.arctan2(v[1], v[0]))), 1)))
# drop duplicates coming from overlaps: keep the longest, then best score
out.sort(key=lambda o: (-len(o["t"]), -o["s"]))
keep = []
for o in out:
    if not any(abs(o["x"] - k["x"]) < k["w"] * .55 and abs(o["y"] - k["y"]) < max(k["h"], o["h"]) * .7 for k in keep):
        keep.append(o)
os.makedirs(f"{ROOT}/piloto/ocr", exist_ok=True)
json.dump(keep, open(f"{ROOT}/piloto/ocr/{name}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print(name, len(keep), "texts", round(time.time() - t0), "s")
print(" | ".join(f"{o['t']}({o['s']:.2f})" for o in sorted(keep, key=lambda o: (o["y"] // 200, o["x"]))[:160]))
