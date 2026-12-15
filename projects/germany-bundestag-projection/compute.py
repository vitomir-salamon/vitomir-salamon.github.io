"""Bundestag projection by constituency (Wahlkreis) – EU Meets Data.

Model: PROPORTIONAL SWING.
  For every party p:  factor_p = poll_average_p / second_vote_share_2025_p   (national)
  For every district: projected_first_vote_p = first_vote_share_2025_p * factor_p
  Projected leader = party with the highest projected first-vote share.
  CDU and CSU both get the CDU/CSU factor (polls only report the union).

Sources
  - 2025 results: Die Bundeswahlleiterin, kerg2.csv (final, 14.03.2025), dl-de/by-2-0
  - Boundaries:   Die Bundeswahlleiterin, btw25_geometrie_wahlkreise_shp_geo (generalised)
  - Polls:        wahlrecht.de, latest poll of each of 8 institutes (fetched 14.12.2026), polls.csv

Outputs: districts.csv, summary.csv, remotion/src/data.json
Run:  py compute.py
"""
import csv, json, os, math, collections
import shapefile
from shapely.geometry import shape, mapping
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "raw")

PARTIES = ["AfD", "CDU", "CSU", "SPD", "GRÜNE", "DIE LINKE", "FDP", "BSW"]
POLL_KEY = {"AfD": "AfD", "CDU": "CDU/CSU", "CSU": "CDU/CSU", "SPD": "SPD", "GRÜNE": "GRÜNE",
            "DIE LINKE": "DIE LINKE", "FDP": "FDP", "BSW": "BSW"}

def num(s):
    return float(s.replace(",", ".")) if s.strip() else None

# ---------- polls ----------
polls = list(csv.DictReader(open(os.path.join(HERE, "polls.csv"), encoding="utf-8")))
assert len(polls) == 8, "expected latest poll of 8 institutes"
avg = {}
for k in ["CDU/CSU", "AfD", "SPD", "GRÜNE", "DIE LINKE", "FDP", "BSW"]:
    vals = [float(r[k]) for r in polls if r[k]]
    avg[k] = sum(vals) / len(vals)
avg["OTHER"] = 100 - sum(avg.values())

# ---------- 2025 results ----------
rows = list(csv.reader(open(os.path.join(RAW, "kerg2.csv"), encoding="utf-8-sig"), delimiter=";"))[10:]
nat2 = {}       # national second-vote %
for r in rows:
    if r[2] == "Bund" and r[10] == "2" and r[7] == "Partei":
        nat2[r[8].upper()] = num(r[12])
nat2["CDU/CSU"] = nat2["CDU"] + nat2["CSU"]
main2 = sum(nat2[POLL_KEY[p].upper()] if p not in ("CDU", "CSU") else 0 for p in PARTIES) + nat2["CDU/CSU"]
nat2["OTHER"] = 100 - main2

factor = {p: avg[POLL_KEY[p]] / nat2[POLL_KEY[p].upper()] for p in PARTIES}
# "Others" are a mix of small parties and local candidates (e.g. Freie Wähler in Bavaria); polls say nothing
# about any single one of them, so their district shares are kept as in 2025 (factor 1).
factor["OTHER"] = 1.0

first = collections.defaultdict(dict)  # wk -> party -> %
names = {}
for r in rows:
    if r[2] == "Wahlkreis" and r[10] == "1" and r[7] != "System-Gruppe":
        v = num(r[12])
        if v is None:
            continue
        p = r[8].upper()
        p = "AfD" if p == "AFD" else p
        key = p if p in PARTIES else "OTHER"
        first[int(r[3])][key] = first[int(r[3])].get(key, 0) + v
        names[int(r[3])] = r[4]
assert len(first) == 299

def leader(d):
    return max(d.items(), key=lambda kv: kv[1])

res = {}
for wk, d in first.items():
    # independents/others: keep each "OTHER" share as one block (no single independent won in 2025)
    proj = {p: v * factor[p] for p, v in d.items()}
    tot = sum(proj.values())
    proj = {p: v * 100 / tot for p, v in proj.items()}
    w25, s25 = leader(d)
    wp, sp = leader(proj)
    second = sorted(proj.values(), reverse=True)[1]
    res[wk] = dict(w25=w25, proj=wp, margin=sp - second, d25=d, dproj=proj)

c25 = collections.Counter(v["w25"] for v in res.values())
cpr = collections.Counter(v["proj"] for v in res.values())
assert sum(c25.values()) == 299 and sum(cpr.values()) == 299
print("poll avg:", {k: round(v, 2) for k, v in avg.items()})
print("factors:", {k: round(v, 3) for k, v in factor.items()})
print("2025 first-vote leaders:", dict(c25))
print("projected leaders:     ", dict(cpr))
flips = sum(1 for v in res.values() if v["w25"] != v["proj"])
print("districts changing hands:", flips)

# ---------- geometry ----------
sf = shapefile.Reader(os.path.join(RAW, "wk", "btw25_geometrie_wahlkreise_shp_geo.shp"))
LAT0 = 51.2
K = math.cos(math.radians(LAT0))
geoms = {}
lands = {}
for sr in sf.iterShapeRecords():
    wk = int(sr.record["WKR_NR"])
    geoms[wk] = shape(sr.shape.__geo_interface__)
    lands[wk] = sr.record["LAND_NAME"]
assert set(geoms) == set(res)
minx, miny, maxx, maxy = unary_union(list(geoms.values())).bounds
W = 960.0                      # map width in px (Remotion viewBox units)
sx = W / ((maxx - minx) * K)
H = (maxy - miny) * sx

def proj_xy(lon, lat):
    return ((lon - minx) * K * sx, (maxy - lat) * sx)

from shapely.ops import transform
def to_px(g):
    return transform(lambda x, y, z=None: proj_xy(x, y), g)

def path_d(g):
    polys = [g] if g.geom_type == "Polygon" else list(g.geoms)
    out = []
    for pg in polys:
        if pg.area < 1.5:       # drop specks (tiny islands) < 1.5 px²
            continue
        for ring in [pg.exterior] + list(pg.interiors):
            pts = list(ring.coords)
            out.append("M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in pts[:-1]) + "Z")
    return "".join(out)

dist = []
for wk in sorted(res):
    g = to_px(geoms[wk]).simplify(0.6, preserve_topology=True)
    c = g.representative_point()
    v = res[wk]
    dist.append(dict(id=wk, name=names[wk], land=lands[wk], d=path_d(g), cx=round(c.x, 1),
                     cy=round(c.y, 1), area=round(g.area, 1), w25=v["w25"], proj=v["proj"],
                     margin=round(v["margin"], 2)))

outline = to_px(unary_union(list(geoms.values()))).simplify(0.8)

# ---------- write ----------
os.makedirs(os.path.join(HERE, "remotion", "src"), exist_ok=True)
data = dict(width=W, height=round(H, 1), districts=dist, outline=path_d(outline),
            counts25=dict(c25), countsProj=dict(cpr), pollAvg={k: round(v, 1) for k, v in avg.items()},
            flips=flips, pollRange="17 Nov - 13 Dec 2026")
json.dump(data, open(os.path.join(HERE, "remotion", "src", "data.json"), "w", encoding="utf-8"),
          ensure_ascii=False, separators=(",", ":"))

with open(os.path.join(HERE, "districts.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["wkr_nr", "name", "land", "leader_2025_first_vote", "projected_leader", "projected_margin_pts"]
               + [f"first25_{p}" for p in PARTIES + ["OTHER"]] + [f"proj_{p}" for p in PARTIES + ["OTHER"]])
    for wk in sorted(res):
        v = res[wk]
        w.writerow([wk, names[wk], lands[wk], v["w25"], v["proj"], round(v["margin"], 2)]
                   + [round(v["d25"].get(p, 0), 2) for p in PARTIES + ["OTHER"]]
                   + [round(v["dproj"].get(p, 0), 2) for p in PARTIES + ["OTHER"]])
with open(os.path.join(HERE, "summary.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["party", "second_vote_2025_pct", "poll_avg_pct", "factor", "districts_2025", "districts_projected"])
    for p in PARTIES + ["OTHER"]:
        k = "OTHER" if p == "OTHER" else POLL_KEY[p].upper()
        w.writerow([p, round(nat2[k], 2), round(avg["OTHER" if p == "OTHER" else POLL_KEY[p]], 2),
                    round(factor[p], 3), c25.get(p, 0), cpr.get(p, 0)])
print("map px:", W, round(H, 1), "path chars:", sum(len(x["d"]) for x in dist))
