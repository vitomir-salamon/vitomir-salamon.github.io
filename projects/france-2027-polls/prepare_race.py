"""
Turns data/polls_average.csv into public/race.json - one entry per video frame (15 s, 30 fps):
date, smoothed value and smoothed rank position of every candidate, plus the story events.
Time runs faster through quiet months and slower where the race moves (Oct-Dec).

    py prepare_race.py                         (run again after build_average.py or after adding photos)
    py prepare_race.py --photo-credit "AP"     (footer shows Photos: AP when public/photos has files)
"""
import csv, json, math, os, sys, datetime as dt

HERE = os.path.dirname(os.path.abspath(__file__))
FPS, DUR = 30, 15.0
NF = int(FPS * DUR)

rows = list(csv.DictReader(open(os.path.join(HERE, "data", "polls_average.csv"), encoding="utf-8")))
dates = [dt.date.fromisoformat(r["date"]) for r in rows]
cands = [c for c in rows[0] if c not in ("date", "polls_in_window")]
V = [[float(r[c]) if r[c] else 0.0 for c in cands] for r in rows]
ci = {c: i for i, c in enumerate(cands)}
day = {d: i for i, d in enumerate(dates)}

def first_day(cond):
    for i, r in enumerate(V):
        if cond(r):
            return i
    raise SystemExit("event not found")

def stays(i, cond):                       # the event holds from that day to the end
    return all(cond(r) for r in V[i:])

L, P, G = ci["Lisnard"], ci["Philippe"], ci["Glucksmann"]
e_lis = first_day(lambda r: r[L] > 0)
e_pass_p = first_day(lambda r: r[L] > r[P] > 0)
e_pass_g = first_day(lambda r: r[L] > r[G] > 0)
assert stays(e_pass_p, lambda r: r[L] > r[P]) and stays(e_pass_g, lambda r: r[L] > r[G])
final = sorted(cands, key=lambda c: -V[-1][ci[c]])
assert final[:3] == ["Le Pen", "Mélenchon", "Lisnard"], final[:3]

# time warp: (second, date) keyframes, smoothstep inside each segment
KEYS = [(0.0, dt.date(2026, 3, 1)), (0.8, dt.date(2026, 3, 1)), (2.6, dt.date(2026, 6, 30)),
        (5.2, dt.date(2026, 9, 30)), (12.2, dates[-1])]
def date_index(t):
    if t >= KEYS[-1][0]:
        return float(len(dates) - 1)
    for (t0, d0), (t1, d1) in zip(KEYS, KEYS[1:]):
        if t0 <= t < t1:
            x = (t - t0) / (t1 - t0)
            x = x * x * (3 - 2 * x) if (t0, t1) != (2.6, 5.2) else x      # keep pace through the summer
            return day[d0] + (day[d1] - day[d0]) * x
    return 0.0

def values(x):
    i = int(math.floor(x)); f = x - i; j = min(i + 1, len(V) - 1)
    return [V[i][k] * (1 - f) + V[j][k] * f for k in range(len(cands))]

frames, vs, pos, order = [], None, None, None
for k in range(NF):
    t = k / FPS
    x = date_index(t)
    v = values(x)
    vs = v[:] if vs is None else [a + (b - a) * 0.18 for a, b in zip(vs, v)]
    if order is None:
        order = sorted(range(len(cands)), key=lambda i: -vs[i])
    for _ in range(len(order)):
        moved = False
        for j in range(len(order) - 1):
            if vs[order[j + 1]] > vs[order[j]] + 0.3:
                order[j], order[j + 1] = order[j + 1], order[j]; moved = True
        if not moved:
            break
    target = [0] * len(cands)
    for r_, i in enumerate(order):
        target[i] = r_
    pos = target[:] if pos is None else [p + (q - p) * 0.17 for p, q in zip(pos, target)]
    frames.append({"d": dates[int(round(x))].isoformat(), "x": round(x, 3),
                   "v": [round(a, 2) for a in vs], "p": [round(a, 3) for a in pos]})

# exact final values on the last frames (smoothing has converged; check it)
for c in final[:8]:
    assert abs(frames[-1]["v"][ci[c]] - V[-1][ci[c]]) < 0.05, c

def t_of(i):                                  # first frame showing that day
    return next(k for k, f in enumerate(frames) if f["x"] >= i) / FPS

li_first = next(r[L] for r in V if r[L] > 0)
ph_peak = max(r[P] for r in V)
events = [
    {"t": t_of(e_lis) + 0.7, "who": "Lisnard", "text": "Lisnard enters the polls"},
    {"t": t_of(e_pass_p), "who": "Lisnard", "text": "Lisnard passes Philippe"},
    {"t": t_of(e_pass_g), "who": "Lisnard", "text": "Lisnard is third"},
]
photos_dir = os.path.join(HERE, "public", "photos")
photos = {}
for c in cands:
    key = c.lower().replace("é", "e").replace(" ", "").replace("-", "")
    for ext in (".jpg", ".jpeg", ".png", ".webp"):
        if os.path.isfile(os.path.join(photos_dir, key + ext)):
            photos[c] = "photos/" + key + ext
json.dump({"fps": FPS, "cands": cands, "frames": frames, "events": events, "photos": photos,
           "photoCredit": (sys.argv[sys.argv.index("--photo-credit") + 1] if "--photo-credit" in sys.argv and photos else ""),
           "start": dates[0].isoformat(), "end": dates[-1].isoformat(),
           "summary": {"lisFirst": round(li_first), "lisFirstMonth": dates[e_lis].strftime("%b"),
                       "lisLast": round(V[-1][L]), "phPeak": round(ph_peak), "phLast": round(V[-1][P])}},
          open(os.path.join(HERE, "public", "race.json"), "w", encoding="utf-8"), ensure_ascii=False,
          separators=(",", ":"))
print("events:", [(round(e["t"], 2), e["text"]) for e in events], "photos:", list(photos))
