"""Leading party by region for 7 contrasting pairs of voter groups (Spain, 29 Nov 2026, estimate).
CIS 3584 (vote intention + sympathy) calibrated to the official provisional result in every community
(prep_young_vote_2026.py). Pairs chosen with scan_pairs_2026.py (largest differences in party shares).
    py prep_divides_2026.py
"""
import sys, io, contextlib, importlib.util
import pandas as pd, pyreadstat
sys.argv = ["x", "--sav", "../es_young/raw/3584.sav", "--results", "provinces_2026.json"]
spec = importlib.util.spec_from_file_location("p26", "prep_young_vote_2026.py")
with contextlib.redirect_stdout(io.StringIO()):
    p26 = importlib.util.module_from_spec(spec); spec.loader.exec_module(p26)
v = p26.v.copy(); LABEL = p26.LABEL; SHORT = p26.SHORT
extra, _ = pyreadstat.read_sav("../es_young/raw/3584.sav", usecols=["ESTUDIOS", "RELIGION", "MEDIO_1", "CLASESUB", "INGRESHOG"])
v = v.join(extra); A = v.EDADEXACTA
MIN_N = 40
STEPS = [  # key, heading, (label A, mask A), (label B, mask B)
 ("religion", "Religion", ("Practising Catholics", v.RELIGION == 1), ("Atheists", v.RELIGION == 6)),
 ("class", "Social class", ("Upper and upper-middle class", v.CLASESUB == 1), ("Working class", v.CLASESUB == 4)),
 ("age", "Age", ("Aged 18 to 29", A.between(18, 29)), ("Aged 65 and over", A >= 65)),
 ("news", "Main source of news", ("Mostly social media", v.MEDIO_1 == 4), ("Mostly television", v.MEDIO_1 == 2)),
 ("education", "Education", ("University degree", v.ESTUDIOS == 6), ("Lower secondary or less", v.ESTUDIOS.isin([1, 2, 3]))),
 ("income", "Household income", ("Over €3,900 a month", v.INGRESHOG.isin([1, 2])), ("Under €1,800 a month", v.INGRESHOG.isin([5, 6]))),
 ("young_sex", "Young women and men", ("Women aged 18 to 29", (v.SEXO == 2) & A.between(18, 29)),
                                        ("Men aged 18 to 29", (v.SEXO == 1) & A.between(18, 29))),
]
reg, nat = [], []
for key, head, *sides in STEPS:
    for side, (lab, msk) in zip("AB", sides):
        g0 = v[msk]
        s = (g0.w.groupby(g0.party).sum() / g0.w.sum() * 100).sort_values(ascending=False)
        top = [p for p in s.index if p not in ("Others", "BLANK")][:3]
        nat.append(dict(step=key, heading=head, side=side, label=lab, n=len(g0),
                        **{f"p{i+1}": LABEL.get(p, p) for i, p in enumerate(top)},
                        **{f"p{i+1}_pct": round(s[p], 1) for i, p in enumerate(top)}))
        for comm, short in SHORT.items():
            g = g0[g0.region == comm]
            if len(g) < MIN_N:
                reg.append(dict(step=key, side=side, region=short, n=len(g), small=1, lead="", lead_pct="")); continue
            sr = (g.w.groupby(g.party).sum() / g.w.sum() * 100).sort_values(ascending=False)
            t = [p for p in sr.index if p not in ("Others", "BLANK")]
            reg.append(dict(step=key, side=side, region=short, n=len(g), small=0, lead=LABEL.get(t[0], t[0]),
                            lead_pct=round(sr[t[0]], 1)))
reg = pd.DataFrame(reg); nat = pd.DataFrame(nat)
assert len(reg) == len(STEPS) * 2 * 19 and len(nat) == len(STEPS) * 2
reg.to_csv("spain_2026_divides_by_region.csv", index=False); nat.to_csv("spain_2026_divides_national.csv", index=False)
pd.set_option("display.width", 250)
print(nat.to_string(index=False))
print("leaders used:", reg[reg.small == 0].lead.value_counts().to_dict())
print("small per step/side:", reg.groupby(["step", "side"]).small.sum().to_dict())
