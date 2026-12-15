"""Build spain_2023_groups_by_region.csv from CIS study 3420 (post-electoral, Sept 2023) + official 2023 results.

Recalled 2023 vote is re-weighted inside each region so that it matches the official 2023 result there
(CIS respondents over-report PSOE). Then: leading party per region for each voter group.
    py prep_spain_groups.py --sav 3420.sav
"""
import argparse
import numpy as np, pandas as pd, pyreadstat

ap = argparse.ArgumentParser()
ap.add_argument("--sav", default="3420.sav")
ap.add_argument("--official", default="official_2023.csv")
ap.add_argument("--min_n", type=int, default=40)
a = ap.parse_args()

CC = {1: 'Andalucía', 2: 'Aragón', 3: 'Asturias', 4: 'Baleares', 5: 'Canarias', 6: 'Cantabria', 7: 'Castilla-La Mancha',
      8: 'Castilla y León', 9: 'Cataluña', 10: 'Comunidad Valenciana', 11: 'Extremadura', 12: 'Galicia', 13: 'Madrid',
      14: 'Murcia', 15: 'Navarra', 16: 'País Vasco', 17: 'La Rioja', 18: 'Ceuta', 19: 'Melilla'}
df, meta = pyreadstat.read_sav(a.sav)
L = meta.variable_value_labels
df["region"] = df.CCAA.map(CC)
df["vote"] = df.RECUVOTOG1R.map(L["RECUVOTOG1R"])
v = df[df.vote.notna() & ~df.vote.isin(["N.S.", "N.C.", "No recuerda", "N.P.", "En blanco", "Voto nulo"])].copy()

off = pd.read_csv(a.official).set_index("region")
assert len(off) == 19 and set(off.index) == set(CC.values())
for r in off.index:
    s = off.loc[r].sum()
    assert 90 < s <= 100, (r, s)

# ---- calibrate: inside each region, weighted recall = official shares (unlisted parties -> "Others") ----
v["party"] = v.vote
v["w"] = 0.0
for r, g in v.groupby("region"):
    listed = [c for c in off.columns if not np.isnan(off.loc[r, c])]
    target = {c: off.loc[r, c] for c in listed}
    target["Others"] = 100 - sum(target.values())
    party = g.vote.where(g.vote.isin(listed), "Others")
    v.loc[g.index, "party"] = party
    tot = g.PESO.sum()
    share = g.PESO.groupby(party).sum() / tot * 100
    for p_, t in target.items():
        idx = g.index[party == p_]
        if len(idx) == 0:
            assert t < 7, (r, p_, t)          # only small "Others" may be missing (Ceuta)
            continue
        v.loc[idx, "w"] = g.loc[idx, "PESO"] * t / share[p_]
# check: weighted shares reproduce the official result in every region
for r, g in v.groupby("region"):
    s = g.w.groupby(g.party).sum() / g.w.sum() * 100
    for p_ in ("PP", "PSOE"):
        assert abs(s[p_] - off.loc[r, p_]) < 1.6, (r, p_, s[p_], off.loc[r, p_])

age = pd.cut(v.EDAD, [17, 34, 54, 120], labels=["u35", "35-54", "55+"])
GROUPS = [  # key, label on screen, mask
    ("women", "women", v.SEXO == 2),
    ("men", "men", v.SEXO == 1),
    ("u35", "under-35s", age == "u35"),
    ("35_54", "35- to 54-year-olds", age == "35-54"),
    ("55p", "over-55s", age == "55+"),
    ("uni", "university graduates", v.ESTUDIOS == 6),
    ("norelig", "non-religious people", v.RELIGION.isin([4, 5, 6])),
    ("cath", "practising Catholics", v.RELIGION == 1),
    ("work", "people in work", v.SITLAB == 1),
    ("retired", "pensioners", v.SITLAB.isin([2, 3])),
    ("workcl", "self-described working class", v.CLASESUB.isin([4, 5])),
    ("small", "towns under 10,000 people", v.TAMUNI <= 2),
]
NAT = ["PP", "PSOE", "VOX", "Sumar"]
rows = []
for r in off.index:   # actual result
    o = off.loc[r].dropna().sort_values(ascending=False)
    rows.append(dict(group="all", label="everyone (actual result)", region=r, n="", lead=o.index[0],
                     lead_pct=o.iloc[0], second=o.index[1], second_pct=o.iloc[1], too_few=0))
for key, lab, m in GROUPS:
    g0 = v[m]
    for r in off.index:
        g = g0[g0.region == r]
        s = (g.w.groupby(g.party).sum() / g.w.sum() * 100).sort_values(ascending=False) if len(g) else pd.Series(dtype=float)
        few = int(len(g) < a.min_n)
        rows.append(dict(group=key, label=lab, region=r, n=len(g),
                         lead="" if few else s.index[0], lead_pct="" if few else round(s.iloc[0], 1),
                         second="" if few else s.index[1], second_pct="" if few else round(s.iloc[1], 1), too_few=few))
out = pd.DataFrame(rows)
out.to_csv("spain_2023_groups_by_region.csv", index=False, encoding="utf-8")

# national shares per group (calibrated weights; PESO keeps regions in national proportion)
nat = []
nat.append(dict(group="all", **{p_: None for p_ in NAT}))
for key, lab, m in [("all", "", v.region.notna())] + GROUPS:
    g = v[m]
    s = g.w.groupby(g.party).sum() / g.w.sum() * 100
    nat.append(dict(group=key, **{p_: round(s.get(p_, 0), 1) for p_ in NAT}, n=len(g)))
nat = pd.DataFrame(nat[1:])
nat.to_csv("spain_2023_groups_national.csv", index=False, encoding="utf-8")
print(nat.to_string())
print(out[out.group != "all"].pivot(index="region", columns="group", values="lead").to_string())
