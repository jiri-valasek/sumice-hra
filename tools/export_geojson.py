#!/usr/bin/env python3
"""
Export herních dat Šumic do obecných formátů pro další projekty (např. převod do Doomu).

Vstup:  data/map.json + data/heights.bin  (vyrábí tools/build_data.py)
Výstup: data/export/
  sumice.geojson        – všechny vrstvy ve WGS84 (lon, lat), vlastnosti viz HANDOFF.md
  places.csv            – pojmenovaná místa (POI) se souřadnicemi
  heightmap_16bit.png   – výšková mapa (16 bit, šedotón), řádek 0 = sever, sloupec 0 = západ
  heightmap.json        – jak číst výškovou mapu (rozměry, metry na pixel, výška = min + hodnota * scale)

Spuštění (z kořene repa):  python3 tools/export_geojson.py
Závislosti: numpy, Pillow
"""
import csv, json, math, os

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(DATA, "export")

m = json.load(open(os.path.join(DATA, "map.json"), encoding="utf-8"))
LAT0, LON0 = m["origin"]["lat"], m["origin"]["lon"]
M_LAT = 111132.954 - 559.822 * math.cos(2 * math.radians(LAT0))
M_LON = 111412.84 * math.cos(math.radians(LAT0))
W, H = m["size"]


def ll(x, z):
    """Herní metry -> [lon, lat] (GeoJSON pořadí). x = východ, z = jih."""
    return [round(LON0 + x / M_LON, 7), round(LAT0 - z / M_LAT, 7)]


def ring(pts):
    r = [ll(x, z) for x, z in pts]
    if r and r[0] != r[-1]:
        r.append(r[0])
    return r


# odhad výšky stěn stejně jako ve hře (src/world.js, bez náhody)
SMALL = {"garage", "garages", "shed", "carport", "roof", "hut", "kiosk", "container", "static_caravan", "toilets"}
AG = {"barn", "farm_auxiliary", "agricultural", "cowshed", "stable", "industrial", "warehouse", "greenhouse", "manufacture", "service"}
BIG = {"civic", "townhall", "school", "retail", "commercial", "public", "apartments", "office", "kindergarten"}
STYLE_FLOOR = {"ou": 3.1, "ou_wing": 3.0, "zs": 3.4, "ms": 3.0, "mlyn": 3.1, "chalupa": 2.7}


def area(p):
    return abs(sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p)))) / 2


def wall_height(b):
    t = b["t"]
    if t == "church":
        return 10.0
    if t == "chapel":
        return 5.0
    a = area(b["p"])
    small = t in SMALL or a < 22
    ag = not b.get("st") and (t in AG or a > 400)
    floors = b.get("l") or (2 if t in BIG else 1)
    fh = STYLE_FLOOR.get(b.get("st"), 4.5 if ag else 2.5 if small else 2.9)
    wh = 2.5 if small else floors * fh + 0.4
    if b.get("h") and not b.get("st"):
        wh = max(2.2, b["h"] * 0.75)
    return round(wh, 1)


feats = []
F = lambda geom, props: feats.append({"type": "Feature", "geometry": geom, "properties": props})

for r in m["roads"]:
    props = {"layer": "road", "highway": r["t"], "width_m": r["w"], "paved": bool(r["s"])}
    if r.get("b"):
        props["bridge"] = True
    if r.get("h"):
        props["profile_m"] = r["h"]  # výška nad min. terénu v každém bodě (srovnaný podélný profil)
    F({"type": "LineString", "coordinates": [ll(x, z) for x, z in r["p"]]}, props)

for b in m["buildings"]:
    props = {"layer": "building", "building": b["t"], "ground_m": b["y"], "ground_slope_m": b["dy"],
             "wall_height_est_m": wall_height(b)}
    for k, n in (("l", "levels"), ("h", "height_osm_m"), ("n", "name"), ("st", "landmark_style")):
        if k in b:
            props[n] = b[k]
    F({"type": "Polygon", "coordinates": [ring(b["p"])]}, props)

for a in m["areas"]:
    props = {"layer": "area", "class": a["c"]}
    for k, n in (("sp", "sport"), ("su", "surface"), ("pond", "pond")):
        if k in a:
            props[n] = a[k]
    for i, rr in enumerate(a["p"]):
        holes = [ring(h) for h in a.get("holes", [])] if i == 0 else []
        F({"type": "Polygon", "coordinates": [ring(rr)] + holes}, props)

for w in m["water"]:
    if len(w["p"]) < 2:
        continue
    F({"type": "LineString", "coordinates": [ll(x, z) for x, z in w["p"]]},
      {"layer": "waterway", "width_m": w["w"], "depth_m": w["d"], "underground": bool(w.get("u")),
       "surface_m": w.get("h")})

for pd in m.get("ponds", []):
    F({"type": "Polygon", "coordinates": [ring(pd["p"])]}, {"layer": "pond", "water_level_m": pd["h"]})

for r in m.get("rails", []):
    F({"type": "LineString", "coordinates": [ll(x, z) for x, z in r["p"]]},
      {"layer": "railway", "bridge": bool(r.get("b")), "profile_m": r.get("h")})

for p in m["pois"]:
    F({"type": "Point", "coordinates": ll(p["x"], p["z"])}, {"layer": "poi", "name": p["n"], "kind": p["k"]})

z = m.get("zones", {})
if z:
    F({"type": "Polygon", "coordinates": [ring(z["meadow"])]}, {"layer": "zone", "zone": "meadow (louka ke kosení)"})
    F({"type": "Polygon", "coordinates": [ring(z["forest"])]}, {"layer": "zone", "zone": "forest (les ke kácení)"})
    for k in ("tractor", "saw", "pile"):
        F({"type": "Point", "coordinates": ll(z[k][0], z[k][1])}, {"layer": "zone", "zone": k})

# stromy jako body (jen typ a měřítko)
KIND = {0: "deciduous", 1: "forest_deciduous", 2: "orchard", 3: "bush", 4: "conifer"}
F({"type": "MultiPoint", "coordinates": [ll(t[0], t[1]) for t in m["trees"]]},
  {"layer": "trees", "count": len(m["trees"]), "note": "kinds/scales v map.json trees: [x, z, kind, scale(, cuttable)]",
   "kinds": KIND})

os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, "sumice.geojson"), "w", encoding="utf-8") as f:
    json.dump({"type": "FeatureCollection",
               "name": "sumice",
               "attribution": m["attribution"],
               "crs_note": "WGS84 (EPSG:4326), souřadnice [lon, lat]; výšky v metrech nad minimem terénu (terrain.min v heightmap.json)",
               "features": feats}, f, ensure_ascii=False, separators=(",", ":"))

with open(os.path.join(OUT, "places.csv"), "w", encoding="utf-8", newline="") as f:
    wr = csv.writer(f)
    wr.writerow(["name", "kind", "lat", "lon", "game_x_m", "game_z_m"])
    for p in m["pois"]:
        lo, la = ll(p["x"], p["z"])
        wr.writerow([p["n"], p["k"], la, lo, p["x"], p["z"]])

t = m["terrain"]
hb = np.fromfile(os.path.join(DATA, t["file"]), "<u2").reshape(t["h"], t["w"])
Image.fromarray(hb.astype(np.uint16)).save(os.path.join(OUT, "heightmap_16bit.png"))
with open(os.path.join(OUT, "heightmap.json"), "w", encoding="utf-8") as f:
    json.dump({
        "width_px": t["w"], "height_px": t["h"],
        "meters_per_px_x": round(W / (t["w"] - 1), 4), "meters_per_px_z": round(H / (t["h"] - 1), 4),
        "min_elevation_m_asl": t["min"], "scale_m_per_unit": t["scale"],
        "formula": "nadmořská výška [m] = min_elevation_m_asl + hodnota_pixelu * scale_m_per_unit",
        "row0": "sever (LAT_MAX)", "col0": "západ (LON_MIN)",
        "bbox_wgs84": {"lon_min": round(LON0 - W / 2 / M_LON, 6), "lon_max": round(LON0 + W / 2 / M_LON, 6),
                       "lat_min": round(LAT0 - H / 2 / M_LAT, 6), "lat_max": round(LAT0 + H / 2 / M_LAT, 6)},
        "note": "Terén je už upravený pro hru: zahlazený, srovnaný pod silnicemi a domy, s vyhloubenými koryty a rybníky. "
                "Surový výškopis ČÚZK je v data/raw/dmr5g_*.tif.",
    }, f, ensure_ascii=False, indent=2)

print(f"hotovo: {len(feats)} prvků -> {os.path.relpath(OUT, ROOT)}/")
