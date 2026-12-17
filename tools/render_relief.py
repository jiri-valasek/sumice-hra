#!/usr/bin/env python3
"""
Stínovaná mapa reliéfu s vrstevnicemi po 10 m, silnicemi, domy a vodou – pro kontrolu terénu.
(Tímhle jsme odhalili, že terén byl kvůli špatnému výřezu z ČÚZK svisle zdeformovaný.)

Spuštění (z kořene repa):  python3 tools/render_relief.py [výstup.png]
Závislosti: numpy, Pillow
"""
import json, os, sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "data", "export", "relief.png")
d = json.load(open(os.path.join(ROOT, "data", "map.json"), encoding="utf-8"))
t = d["terrain"]
W, H = d["size"]
a = np.fromfile(os.path.join(ROOT, "data", t["file"]), "<u2").reshape(t["h"], t["w"]).astype(float) * t["scale"] + t["min"]
res = W / (t["w"] - 1)

gy, gx = np.gradient(a, res)
az, alt = np.radians(315), np.radians(40)
slope = np.arctan(np.hypot(gx, gy)); aspect = np.arctan2(-gx, gy)
hs = np.clip(np.sin(alt) * np.cos(slope) + np.cos(alt) * np.sin(slope) * np.cos(az - aspect), 0, 1)
n = (a - a.min()) / (a.max() - a.min())
c1, c2, c3 = np.array([120, 170, 90]), np.array([230, 210, 140]), np.array([180, 120, 80])
col = np.where(n[..., None] < 0.5, c1 + (c2 - c1) * (n[..., None] * 2), c2 + (c3 - c2) * ((n[..., None] - 0.5) * 2))
img = (col * (0.35 + 0.75 * hs[..., None])).clip(0, 255).astype(np.uint8)
S = 3
im = Image.fromarray(img).resize((t["w"] * S, t["h"] * S), Image.BILINEAR)
dr = ImageDraw.Draw(im)
P = lambda x, z: ((x + W / 2) / res * S, (z + H / 2) / res * S)
for w in d["water"]:
    if len(w["p"]) > 1 and not w.get("u"):
        dr.line([P(*p) for p in w["p"]], fill=(40, 110, 220), width=3)
for r in d["roads"]:
    if r["t"] in ("footway", "path", "steps"):
        continue
    dr.line([P(*p) for p in r["p"]], fill=(70, 70, 70) if r["s"] else (140, 100, 60), width=3 if r["w"] >= 5 else 2)
for b in d["buildings"]:
    dr.polygon([P(*p) for p in b["p"]], fill=(200, 60, 50))
lv = np.floor(a / 10)
edge = (np.diff(lv, axis=0, prepend=lv[:1]) != 0) | (np.diff(lv, axis=1, prepend=lv[:, :1]) != 0)
for y, x in zip(*np.nonzero(edge)):
    dr.rectangle([x * S, y * S, x * S + 1, y * S + 1], fill=(90, 60, 40))
try:
    f = ImageFont.truetype("DejaVuSans.ttf", 26)
except OSError:
    f = ImageFont.load_default()
for p in d["pois"]:
    if p["k"] in ("church", "townhall", "school", "halt"):
        x, y = P(p["x"], p["z"])
        hgt = a[min(int(y / S), t["h"] - 1), min(int(x / S), t["w"] - 1)]
        dr.text((x + 8, y - 30), f"{p['n']} {hgt:.0f} m", fill=(0, 0, 0), font=f, stroke_width=3, stroke_fill=(255, 255, 255))
dr.text((20, 20), f"Šumice – reliéf (herní terén), vrstevnice po 10 m ({a.min():.0f}–{a.max():.0f} m n. m.), sever nahoře",
        fill=(0, 0, 0), font=f, stroke_width=3, stroke_fill=(255, 255, 255))
os.makedirs(os.path.dirname(out_path), exist_ok=True)
im.save(out_path)
print("uloženo", out_path, im.size)
