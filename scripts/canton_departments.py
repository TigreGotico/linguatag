"""Count the cantons of each oil variety per French department.

Input: the Archives nationales Cantons0.js layer and a departments GeoJSON
(Etalab contours-administratifs). The department of a canton is the one that
holds a point inside the canton polygon. Standard library only.

    python scripts/canton_departments.py Cantons0.js departements-50m.geojson
"""
import json
import sys
from collections import Counter, defaultdict


def rings_of(geom):
    polys = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]
    return polys


def bbox(polys):
    pts = [p for poly in polys for ring in poly for p in ring]
    return (min(p[0] for p in pts), min(p[1] for p in pts),
            max(p[0] for p in pts), max(p[1] for p in pts))


def inside(x, y, polys):
    """Even-odd ray casting over every ring of every polygon."""
    hit = False
    for poly in polys:
        for ring in poly:
            j = len(ring) - 1
            for i in range(len(ring)):
                xi, yi = ring[i]
                xj, yj = ring[j]
                if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
                    hit = not hit
                j = i
    return hit


def representative_point(polys):
    """Midpoint of the longest interior stretch of a horizontal line through the bbox middle."""
    ys = [p[1] for poly in polys for ring in poly for p in ring]
    best = None
    for frac in (0.5, 0.4, 0.6, 0.3, 0.7):
        y = min(ys) + (max(ys) - min(ys)) * frac
        xs = []
        for poly in polys:
            for ring in poly:
                j = len(ring) - 1
                for i in range(len(ring)):
                    xi, yi = ring[i]
                    xj, yj = ring[j]
                    if (yi > y) != (yj > y):
                        xs.append((xj - xi) * (y - yi) / (yj - yi) + xi)
                    j = i
        xs.sort()
        for a, b in zip(xs[0::2], xs[1::2]):
            if best is None or b - a > best[0]:
                best = (b - a, (a + b) / 2, y)
        if best:
            break
    return best[1], best[2]


def load_js(path):
    text = open(path, encoding="utf-8").read()
    return json.loads(text[text.index("{"): text.rindex("}") + 1])


def main(cantons_js, departements_geojson):
    cantons = load_js(cantons_js)["features"]
    deps = json.load(open(departements_geojson, encoding="utf-8"))["features"]
    deps = [(d["properties"]["code"], rings_of(d["geometry"])) for d in deps]
    boxes = {c: bbox(dp) for c, dp in deps}
    per_variety = defaultdict(Counter)
    problems = []
    for f in cantons:
        p = f["properties"]
        polys = rings_of(f["geometry"])
        x, y = representative_point(polys)
        assert inside(x, y, polys), p["CANTON"]
        codes = [c for c, dp in deps
                 if boxes[c][0] <= x <= boxes[c][2] and boxes[c][1] <= y <= boxes[c][3]
                 and inside(x, y, dp)]
        if len(codes) != 1:
            problems.append((p["N° ZONE"], p["DIALECTE"], p["CANTON"], codes))
            continue
        per_variety[(p["N° ZONE"], p["DIALECTE"])][codes[0]] += 1
    print(f"cantons in: {len(cantons)}, assigned: {sum(map(sum, (c.values() for c in per_variety.values())))}, "
          f"0 or 2+ departments: {len(problems)}")
    for row in problems:
        print("PROBLEM", row)
    for (zone, name), c in sorted(per_variety.items(), key=lambda kv: [int(n) for n in kv[0][0].split(".")]):
        print(zone, name, dict(sorted(c.items())))


if __name__ == "__main__":
    main(*sys.argv[1:3])
