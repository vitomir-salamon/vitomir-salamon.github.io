"""Seven theories about Potjera, Croatia's version of The Chase, tested on 1,912 episodes.

Input:  episodes.csv, one row per episode, parsed from the fan-made episode list by Semjon Fedotov (not redistributed here).
Output: the summary tables next to this script, and tests.csv with every comparison and its p-value.
Special episodes for charity (6) count towards the total and the chaser records, not towards the theories.
"""
import csv, os, sys
from collections import Counter, defaultdict
from scipy.stats import binomtest, chi2_contingency

HERE = os.path.dirname(os.path.abspath(__file__))
CHASERS = ["Krešimir", "Mladen", "Morana", "Dean", "Mirko"]
MONTHS = [9, 10, 11, 12, 1, 2, 3, 4, 5, 6]          # a season runs from September to June
MIN_FINALS = 25                                      # names need this many appearances in a final


def load(path):
    E = list(csv.DictReader(open(path, encoding="utf-8")))
    for r in E:
        r["win"] = int(r["lovac_pobijedio"] == "0")  # 1 = the contestants won
        r["special"] = r["specijal"] == "1"
        r["month"], r["year"] = int(r["datum"][5:7]), int(r["datum"][:4])
        r["steps"] = int(r["koraci_tim"]) if r["koraci_tim"] else None
        r["left"] = int(r["preostalo_s"]) if r["preostalo_s"] else None
    return E


def tally(rows, key):
    n, w = Counter(), Counter()
    for r in rows:
        n[key(r)] += 1; w[key(r)] += r["win"]
    return {k: (n[k], w[k]) for k in n}


def p_two(a, b):
    """Chi-squared test on two or more (episodes, wins) groups."""
    return chi2_contingency([[w, n - w] for n, w in (a, b)])[1]


def longest(rows):
    """Longest run of chaser wins: (length, index of the first episode in the run)."""
    best = run = start = 0
    for i, r in enumerate(rows):
        run = 0 if r["win"] else run + 1
        if run > best: best, start = run, i - run + 1
    return best, start


def analyse(E, names):
    R = [r for r in E if not r["special"]]
    add = lambda G: (len(G), sum(r["win"] for r in G))
    A = dict(total=add(E), regular=add(R))
    A["chasers"] = {c: add([r for r in E if r["lovac"] == c]) for c in CHASERS}
    k = [r for r in E if r["lovac"] == "Krešimir"]
    A["run"] = longest(k); A["kseq"] = "".join(str(r["win"]) for r in k)
    A["run_dates"] = [k[A["run"][1]]["datum"], k[A["run"][1] + A["run"][0] - 1]["datum"]]
    s = [r["left"] for r in R if r["left"] is not None and not r["win"]]
    A["seconds"] = [sum(min(x // 10, 9) == b for x in s) for b in range(10)]
    A["median_left"] = sorted(s)[len(s) // 2]; A["last_second"] = sum(x <= 1 for x in s)
    m = tally(R, lambda r: r["month"]); A["months"] = {k: m[k] for k in MONTHS}
    st = tally([r for r in R if r["steps"] is not None], lambda r: min(max(r["steps"], 8), 20)); A["steps"] = dict(sorted(st.items()))
    A["round"] = [(int(r["epizoda"]), r["win"]) for r in R if r["epizoda"] and int(r["epizoda"]) % 100 == 0]
    A["names"] = [(r["ime"], int(r["u_finalu"]), int(r["pobjede"])) for r in names]
    f = [r for r in R if r["u_finalu"] != "0" and r["poznati_igraci"] == "1"]
    A["name_avg"] = sum(int(r["u_finalu"]) for r in f if r["win"]) / sum(int(r["u_finalu"]) for r in f)

    ch = A["chasers"]; rest = lambda g, whole: (whole[0] - g[0], whole[1] - g[1]); five = tuple(map(sum, zip(*ch.values())))
    spring = tuple(map(sum, zip(*(A["months"][x] for x in (3, 4, 5))))); autumn = tuple(map(sum, zip(*(A["months"][x] for x in (10, 11)))))
    jub = (len(A["round"]), sum(w for _, w in A["round"]))
    A["spring"], A["autumn"], A["jub"] = spring, autumn, jub
    rate = lambda g: f"{100 * g[1] / g[0]:.1f}% of {g[0]:,}"
    A["tests"] = [
        ("Krešimir is the hardest chaser to beat", "Krešimir", rate(ch["Krešimir"]), "the other four", rate(rest(ch["Krešimir"], five)), p_two(ch["Krešimir"], rest(ch["Krešimir"], five))),
        ("Morana is the weakest chaser", "Morana", rate(ch["Morana"]), "Dean", rate(ch["Dean"]), p_two(ch["Morana"], ch["Dean"])),
        ("Spring is harder", "March to May", rate(spring), "other months", rate(rest(spring, A["regular"])), p_two(spring, rest(spring, A["regular"]))),
        ("Autumn is harder", "October and November", rate(autumn), "other months", rate(rest(autumn, A["regular"])), p_two(autumn, rest(autumn, A["regular"]))),
        ("Round-number episodes are easier", "every 100th episode", rate(jub), "all other episodes", rate(rest(jub, A["regular"])),
         binomtest(jub[1], jub[0], rest(jub, A["regular"])[1] / rest(jub, A["regular"])[0]).pvalue),
        ("Some first names win more", f"{len(names)} names", "19% to 50%", "average", f"{100 * A['name_avg']:.1f}%",
         chi2_contingency([[w, n - w] for _, n, w in A["names"]])[1]),
    ]
    return A


def write(A, out):
    def w(name, head, rows):
        with open(os.path.join(out, name), "w", newline="", encoding="utf-8") as fh:
            c = csv.writer(fh); c.writerow(head); c.writerows(rows)
    share = lambda n, k: round(100 * k / n, 1)
    H = ["episodes", "contestants_won", "share_won"]
    w("by_chaser.csv", ["chaser"] + H, [(c, n, k, share(n, k)) for c, (n, k) in A["chasers"].items()])
    w("by_month.csv", ["month"] + H, [(m, n, k, share(n, k)) for m, (n, k) in A["months"].items()])
    w("by_steps.csv", ["steps"] + H, [({8: "8 or fewer", 20: "20 or more"}.get(s, s), n, k, share(n, k)) for s, (n, k) in A["steps"].items()])
    w("seconds_left.csv", ["seconds_left", "catches"], [("90 or more" if b == 9 else f"{b * 10}-{b * 10 + 9}", n) for b, n in enumerate(A["seconds"])])
    w("round_episodes.csv", ["episode", "contestants_won"], A["round"])
    w("tests.csv", ["theory", "group", "won", "compared_with", "won_there", "p_value"], [(*t[:5], f"{t[5]:.4f}") for t in A["tests"]])


if __name__ == "__main__":
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..")
    A = analyse(load(os.path.join(src, "potjera_epizode.csv")), list(csv.DictReader(open(os.path.join(src, "potjera_imena.csv"), encoding="utf-8"))))
    write(A, HERE)
    sys.stdout.reconfigure(encoding="utf-8")
    for k, v in A.items(): print(k, v)
