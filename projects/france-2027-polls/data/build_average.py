"""Rolling average of French 2027 first-round polls (lead scenario of each poll).
For each day: latest poll of each pollster whose fieldwork ended in the previous 45 days;
weight = sqrt(n/1000) capped 0.5-2, halved every 14 days of age; a candidate is averaged over
the polls in that set that tested them (needs at least 2). Writes polls_first_round.csv + polls_average.csv."""
import csv, datetime as dt, math, os
HERE = os.path.dirname(os.path.abspath(__file__))
polls = []
for line in open(os.path.join(HERE, "polls_raw.txt"), encoding="utf-8"):
    if not line.strip():
        continue
    p, s, e, n, vals = line.strip().split(",", 4)
    v = {k: float(x) for k, x in (kv.split("=") for kv in vals.split(";"))}
    full = len(v) >= 8
    if full:
        assert 85 <= sum(v.values()) <= 102, (p, e, sum(v.values()))
    polls.append(dict(pollster=p, start=s, end=dt.date.fromisoformat(e), n=int(n), v=v, full=full))
assert len(polls) == 54, len(polls)
with open(os.path.join(HERE, "polls_first_round.csv"), "w", newline="", encoding="utf-8") as f:
    names = sorted({k for p in polls for k in p["v"]})
    w = csv.writer(f); w.writerow(["pollster", "start", "end", "n", "complete_row"] + names)
    for p in polls:
        w.writerow([p["pollster"], p["start"], p["end"], p["n"], int(p["full"])] + [p["v"].get(k, "") for k in names])
WIN, HALF = 45, 14
d0, d1 = dt.date(2026, 3, 1), max(p["end"] for p in polls)
rows = []
d = d0
while d <= d1:
    latest = {}
    for p in polls:
        if 0 <= (d - p["end"]).days < WIN and (p["pollster"] not in latest or p["end"] > latest[p["pollster"]]["end"]):
            latest[p["pollster"]] = p
    avg = {}
    for c in {k for p in latest.values() for k in p["v"]}:
        num = den = 0.0; k = 0
        for p in latest.values():
            if c in p["v"]:
                wgt = min(2, max(0.5, math.sqrt(p["n"] / 1000))) * 0.5 ** ((d - p["end"]).days / HALF)
                num += wgt * p["v"][c]; den += wgt; k += 1
        if k >= 2 or len(latest) == 1:
            avg[c] = round(num / den, 2)
    rows.append((d, len(latest), avg))
    d += dt.timedelta(days=1)
cands = sorted({c for _, _, a in rows for c in a})
with open(os.path.join(HERE, "polls_average.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["date", "polls_in_window"] + cands)
    for d, k, a in rows:
        w.writerow([d, k] + [a.get(c, "") for c in cands])
print("days", len(rows), "cands", cands)
for d, k, a in rows[::21] + [rows[-1]]:
    top = sorted(a.items(), key=lambda x: -x[1])[:8]
    print(d, k, " ".join(f"{c}:{v:.1f}" for c, v in top))
