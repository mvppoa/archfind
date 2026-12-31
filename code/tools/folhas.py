"""Numbered contact sheets of name crops for visual review.
Usage: python tools/folhas.py <map> <high|medium|rest> [sample_n]   -> piloto/rev/<map>-<kind>-N.jpg + .json (order)
"""
import json, os, random, sys
from PIL import Image, ImageDraw, ImageFont
Image.MAX_IMAGE_PIXELS = None
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
name, kind = sys.argv[1:3]
n = int(sys.argv[3]) if len(sys.argv) > 3 else 0
d = json.load(open(f"{ROOT}/piloto/nomes/{name}.json", encoding="utf-8"))
L = [o for o in d["linked"] if (o["conf"] == kind if kind == "medium" else (o["conf"] == "high") == (kind == "high"))] + (d["unidentified"] if kind == "rest" else [])
if n and len(L) > n:
    random.seed(int(sys.argv[4]) if len(sys.argv) > 4 else 1); L = random.sample(L, n)
im = Image.open(f"{ROOT}/piloto/img/{name}.jpg")
F = ImageFont.truetype("arial.ttf", 17)
CW, CH, COL, ROW = 330, 150, 6, 9
os.makedirs(f"{ROOT}/piloto/rev", exist_ok=True)
json.dump(L, open(f"{ROOT}/piloto/rev/{name}-{kind}.json", "w", encoding="utf-8"), ensure_ascii=False)
for p in range(0, len(L), COL * ROW):
    S = Image.new("RGB", (CW * COL, CH * ROW), "white"); D = ImageDraw.Draw(S)
    for i, o in enumerate(L[p:p + COL * ROW]):
        w = max(o["w"] * 1.9, o["h"] * 4.5); h = w * (CH - 26) / (CW - 8)
        c = im.crop((int(o["x"] - w / 2), int(o["y"] - h / 2), int(o["x"] + w / 2), int(o["y"] + h / 2))).resize((CW - 8, CH - 26), Image.LANCZOS)
        X, Y = i % COL * CW, i // COL * CH
        S.paste(c, (X + 2, Y + 24))
        D.text((X + 4, Y + 2), f"{p + i} {o['text'][:13]} > {o.get('place', '?')[:18]}", fill="red" if o.get("conf", "") in ("low", "") else "blue", font=F)
    S.save(f"{ROOT}/piloto/rev/{name}-{kind}-{p // (COL * ROW)}.jpg", quality=88)
print(name, kind, len(L))
