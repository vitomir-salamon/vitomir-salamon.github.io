"""Scan contrasting voter groups in CIS 3584 (calibrated to the 29N result) for the largest differences."""
import sys, io, contextlib, importlib.util
import numpy as np, pandas as pd, pyreadstat
sys.argv = ["x", "--sav", "../es_young/raw/3584.sav", "--results", "provinces_2026.json"]
spec = importlib.util.spec_from_file_location("p26", "prep_young_vote_2026.py")
with contextlib.redirect_stdout(io.StringIO()):
    p26 = importlib.util.module_from_spec(spec); spec.loader.exec_module(p26)
v = p26.v.copy()
extra, _ = pyreadstat.read_sav("../es_young/raw/3584.sav", usecols=["ESTUDIOS", "RELIGION", "TAMUNI", "CAPITAL", "CLASESUB",
                               "SITLAB", "REDES", "MEDIO_1", "INGRESHOG", "ADQUINAC", "ECIVIL"])
v = v.join(extra)
A = v.EDADEXACTA
PAIRS = {
 "young_sex": (("Women aged 18-29", (v.SEXO == 2) & A.between(18, 29)), ("Men aged 18-29", (v.SEXO == 1) & A.between(18, 29))),
 "sex": (("Women", v.SEXO == 2), ("Men", v.SEXO == 1)),
 "age": (("Aged 18-29", A.between(18, 29)), ("Aged 65+", A >= 65)),
 "religion": (("Practising Catholics", v.RELIGION == 1), ("Atheists", v.RELIGION == 6)),
 "religion2": (("Practising Catholics", v.RELIGION == 1), ("Non-religious", v.RELIGION.isin([4, 5, 6]))),
 "town": (("Towns under 10,000", v.TAMUNI <= 2), ("Regional & provincial capitals", v.CAPITAL.isin([1, 2]))),
 "town2": (("Villages under 2,000", v.TAMUNI == 1), ("Cities over 400,000", v.TAMUNI >= 6)),
 "news": (("News mainly from social media", v.MEDIO_1 == 4), ("News mainly from TV", v.MEDIO_1 == 2)),
 "net": (("Follow politics on TikTok", v.REDES == 3), ("Follow politics on Facebook", v.REDES == 4)),
 "net2": (("Follow politics on Instagram", v.REDES == 1), ("Follow politics on X", v.REDES == 6)),
 "edu": (("University degree", v.ESTUDIOS == 6), ("Lower secondary or less", v.ESTUDIOS.isin([1, 2, 3]))),
 "income": (("Household income over 3,900 €", v.INGRESHOG.isin([1, 2])), ("Under 1,800 €", v.INGRESHOG.isin([5, 6]))),
 "class": (("Upper / upper-middle class", v.CLASESUB == 1), ("Working class", v.CLASESUB == 4)),
 "work": (("Unemployed", v.SITLAB.isin([4, 5])), ("In work", v.SITLAB == 1)),
 "study_ret": (("Students", v.SITLAB == 6), ("Pensioners", v.SITLAB.isin([2, 3]))),
 "nat": (("Naturalised Spaniards", v.ADQUINAC == 2), ("Spanish from birth", v.ADQUINAC == 1)),
 "marital": (("Single", v.ECIVIL == 2), ("Married", v.ECIVIL == 1)),
}
MAIN = ["PP", "PSOE", "VOX", "FA"]
def shares(m):
    g = v[m]; s = g.w.groupby(g.party).sum() / g.w.sum() * 100
    return s, g
rows = []
for k, ((la, ma), (lb, mb)) in PAIRS.items():
    sa, ga = shares(ma); sb, gb = shares(mb)
    allp = sa.index.union(sb.index)
    tvd = 0.5 * sum(abs(sa.get(p, 0) - sb.get(p, 0)) for p in allp)
    # regions with >=40 interviews in both groups, and in how many the leader differs
    ok = diff = 0
    for comm in p26.SHORT:
        a_ = ga[ga.region == comm]; b_ = gb[gb.region == comm]
        if len(a_) >= 40 and len(b_) >= 40:
            ok += 1
            la_ = (a_.w.groupby(a_.party).sum()).drop(["Others", "BLANK"], errors="ignore").idxmax()
            lb_ = (b_.w.groupby(b_.party).sum()).drop(["Others", "BLANK"], errors="ignore").idxmax()
            diff += la_ != lb_
    rows.append(dict(pair=k, A=la, B=lb, nA=len(ga), nB=len(gb), TVD=round(tvd, 1),
                     **{f"{p}_A": round(sa.get(p, 0), 1) for p in MAIN}, **{f"{p}_B": round(sb.get(p, 0), 1) for p in MAIN},
                     regions_ok=ok, leader_differs=diff))
out = pd.DataFrame(rows).sort_values("TVD", ascending=False)
pd.set_option("display.width", 300); print(out.to_string(index=False))
out.to_csv("pair_scan_2026.csv", index=False)
