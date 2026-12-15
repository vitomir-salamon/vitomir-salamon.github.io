"""Young men vs young women (18-29) in Spain's 29 Nov 2026 election: estimated party shares, national and by region.

Method (as in our 2023 "if only..." video): CIS study 3584 (pre-election macro-survey, 7-30 Oct 2026, 45,074 interviews),
vote intention + sympathy (VOTOSIMG) among respondents who name a party or blank vote. Inside each autonomous community the
weights are calibrated so that the whole sample reproduces the official provisional 2026 result there; then shares are read
for men and women aged 18-29. Estimates, not counted votes.
    py prep_young_vote_2026.py --sav raw/3584.sav --results provinces_2026.json
"""
import argparse, json
import numpy as np, pandas as pd, pyreadstat

ap = argparse.ArgumentParser()
ap.add_argument("--sav", default="raw/3584.sav")
ap.add_argument("--results", default="provinces_2026.json")
ap.add_argument("--min_n", type=int, default=60)
a = ap.parse_args()

CC = {1: "Andalucía", 2: "Aragón", 3: "Principado de Asturias", 4: "Illes Balears", 5: "Canarias", 6: "Cantabria",
      7: "Castilla-La Mancha", 8: "Castilla y León", 9: "Catalunya", 10: "Comunitat Valenciana", 11: "Extremadura",
      12: "Galicia", 13: "Comunidad de Madrid", 14: "Región de Murcia", 15: "Comunidad Foral de Navarra",
      16: "País Vasco", 17: "La Rioja", 18: "Ciudad Autónoma de Ceuta", 19: "Ciudad Autónoma de Melilla"}
SHORT = {"Principado de Asturias": "Asturias", "Illes Balears": "Balearic Islands", "Comunitat Valenciana": "Valencia",
         "Comunidad de Madrid": "Madrid", "Región de Murcia": "Murcia", "Comunidad Foral de Navarra": "Navarre",
         "Ciudad Autónoma de Ceuta": "Ceuta", "Ciudad Autónoma de Melilla": "Melilla", "Catalunya": "Catalonia",
         "Andalucía": "Andalusia", "Aragón": "Aragon", "Canarias": "Canary Islands", "Castilla-La Mancha": "Castile-La Mancha",
         "Castilla y León": "Castile and León", "Galicia": "Galicia", "Extremadura": "Extremadura",
         "País Vasco": "Basque Country", "La Rioja": "La Rioja", "Cantabria": "Cantabria"}
SURVEY2OFF = {"PSOE": "PSOE", "PP": "PP", "VOX": "VOX",
              "Frente Amplio (CHA-FA en Aragón y Comuns-FA en Cataluña)": "FA", "Ara Més-Front Ampli": "FA",
              "ERC": "ERC", "Junts": "JxCat", "EH Bildu": "EH BILDU", "EAJ-PNV": "EAJ-PNV", "BNG": "BNG",
              "Compromís: Front Valencià": "COMPROMIS-EUPV-PODEM-ERPV", "Adelante Andalucía": "ADELANTE ANDALUCÍA",
              "Se Acabó La Fiesta": "SALF", "Coalición Canaria-Municipalistas Primero Canarias": "CCa",
              "UPN-PP": "UPN-PP", "Podemos": "PODEMOS", "En blanco": "BLANK"}
LABEL = {"FA": "Frente Amplio", "JxCat": "Junts", "EH BILDU": "EH Bildu", "EAJ-PNV": "PNV",
         "COMPROMIS-EUPV-PODEM-ERPV": "Compromís", "ADELANTE ANDALUCÍA": "Adelante", "VOX": "Vox", "BLANK": "Blank",
         "Others": "Others"}

# ---- official result per community (share of valid votes; blank = valid - party votes) ----
res = json.load(open(a.results, encoding="utf-8"))
off = {}
for x in res:
    c = off.setdefault(x["community"], {"_valid": 0})
    c["_valid"] += x["valid"]
    for r in x["rows"]:
        c[r["group"]] = c.get(r["group"], 0) + r["votes"]
OFF = {}
for comm, c in off.items():
    valid = c.pop("_valid"); s = {k: 100 * v / valid for k, v in c.items()}
    s["BLANK"] = 100 - sum(s.values()); OFF[comm] = s
assert set(OFF) == set(CC.values()), set(OFF) ^ set(CC.values())

# ---- survey ----
df, meta = pyreadstat.read_sav(a.sav, usecols=["CCAA", "SEXO", "EDADEXACTA", "VOTOSIMG", "PESO"])
L = meta.variable_value_labels["VOTOSIMG"]
df["region"] = df.CCAA.map(CC)
df["lab"] = df.VOTOSIMG.map(L)
v = df[~df.lab.isin(["Ninguno", "N.S.", "N.C.", "Voto nulo"])].copy()
v["party0"] = v.lab.map(SURVEY2OFF).fillna("Others")
print("respondents naming a party or blank:", len(v), "of", len(df))

v["party"] = v.party0; v["w"] = 0.0
for comm, g in v.groupby("region"):
    o = OFF[comm]
    cnt = g.party0.value_counts()
    listed = [p for p, s in o.items() if s >= 1.0 and cnt.get(p, 0) >= 5]
    party = g.party0.where(g.party0.isin(listed), "Others")
    target = {p: o[p] for p in listed}; target["Others"] = 100 - sum(target.values())
    share = g.PESO.groupby(party).sum() / g.PESO.sum() * 100
    v.loc[g.index, "party"] = party
    for p, t in target.items():
        idx = g.index[party == p]
        if len(idx) == 0:
            assert t < 3, (comm, p, t); continue
        v.loc[idx, "w"] = g.loc[idx, "PESO"] * t / share[p]
for comm, g in v.groupby("region"):            # check calibration
    s = g.w.groupby(g.party).sum() / g.w.sum() * 100
    for p in [q for q in ("PP", "UPN-PP", "PSOE", "VOX") if q in s.index and OFF[comm].get(q, 0) >= 1]:
        assert abs(s[p] - OFF[comm][p]) < 0.6, (comm, p, s[p], OFF[comm][p])

young = v.EDADEXACTA.between(18, 29)
GROUPS = [("all", "Everyone (actual result)", v.region.notna()),
          ("men_18_29", "Men 18-29", young & (v.SEXO == 1)),
          ("women_18_29", "Women 18-29", young & (v.SEXO == 2))]
LEFT = ["PSOE", "FA", "ERC", "EH BILDU", "BNG", "COMPROMIS-EUPV-PODEM-ERPV", "ADELANTE ANDALUCÍA", "PODEMOS"]
RIGHT = ["PP", "VOX", "UPN-PP", "SALF"]

def shares(g):
    s = g.w.groupby(g.party).sum() / g.w.sum() * 100
    return s.sort_values(ascending=False)

rows_nat, rows_reg = [], []
for key, lab, m in GROUPS:
    g = v[m]; s = shares(g)
    rows_nat.append(dict(group=key, label=lab, n=len(g), **{LABEL.get(p, p): round(x, 1) for p, x in s.items()},
                         left=round(s.reindex(LEFT).fillna(0).sum(), 1), pp_vox=round(s.get("PP", 0) + s.get("VOX", 0), 1),
                         right=round(s.reindex(RIGHT).fillna(0).sum(), 1)))
    for comm in CC.values():
        gr = g[g.region == comm]; sr = shares(gr) if len(gr) else pd.Series(dtype=float)
        top = [p for p in sr.index if p not in ("Others", "BLANK")][:3]
        rows_reg.append(dict(group=key, region=SHORT[comm], n=len(gr), small_sample=int(len(gr) < a.min_n),
                             lead=LABEL.get(top[0], top[0]) if top else "",
                             **{f"p{i+1}": LABEL.get(p, p) for i, p in enumerate(top)},
                             **{f"p{i+1}_pct": round(sr[p], 1) for i, p in enumerate(top)},
                             PP=round(sr.get("PP", 0), 1), PSOE=round(sr.get("PSOE", 0), 1), Vox=round(sr.get("VOX", 0), 1),
                             pp_vox=round(sr.get("PP", 0) + sr.get("VOX", 0), 1)))
nat = pd.DataFrame(rows_nat); reg = pd.DataFrame(rows_reg)
nat.to_csv("spain_2026_young_vote_national.csv", index=False, encoding="utf-8")
reg.to_csv("spain_2026_young_vote_by_region.csv", index=False, encoding="utf-8")
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
print(nat.fillna("").to_string(index=False))
for key in ("men_18_29", "women_18_29"):
    print("\n", key); print(reg[reg.group == key].drop(columns="group").to_string(index=False))
