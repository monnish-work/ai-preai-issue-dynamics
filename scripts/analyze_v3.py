"""
analyze_v3.py - paired repository-level analysis requested on 22 November:
  * Wilcoxon signed-rank test on the matched pairs (AI-declared minus Pre-AI) instead of Mann-Whitney;
  * Holm correction over a small family of four main tests (all four quality attributes together);
    per-attribute tests are reported as a separate, exploratory family (Holm within that family);
  * every table for three pair sets: all pairs, pairs where both repositories have >= 10 stars
    (the Pre-AI threshold, as in the professor's experiments), and the strict-rule pairs (tier S);
  * lifetimes in days: restricted mean lifetime up to a horizon common to both repositories of a pair
    (the shorter of the two observation windows), so that pairs with very different window lengths are
    compared over the same number of days; censoring shares and window lengths are reported.

Usage:  python scripts/analyze_v3.py <tag>        (ext = whole history, ext_paired = AI-declaration windows)
Input : data/derived_<tag>/{issue_histories,snapshots}.csv, results_<tag>/v2/repo_measures.csv (from analyze_v2.py),
        data/study_repos_phase*.csv
Output: results_<tag>/v3/{pair_differences,main_tests,exploratory_tests,lifetime_days,censoring_by_group}.csv
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parent.parent
TAG = sys.argv[1] if len(sys.argv) > 1 else "ext"
D = ROOT / "data" / f"derived_{TAG}"
R = ROOT / f"results_{TAG}" / "v3"
R.mkdir(parents=True, exist_ok=True)
PRIMARY = {("sonarqube", "maintainability"), ("sonarqube", "reliability"), ("semgrep", "security"), ("ruff", "performance")}
ATTRS = ["maintainability", "reliability", "security", "performance"]

st = pd.concat([pd.read_csv(f) for f in sorted((ROOT / "data").glob("study_repos_phase*.csv"))])
st["tier"] = st.get("tier", pd.Series(index=st.index, dtype=object)).fillna("S")
info = st.set_index("repo")
RM = pd.read_csv(ROOT / f"results_{TAG}" / "v2" / "repo_measures.csv")
H = pd.read_csv(D / "issue_histories.csv", keep_default_na=False,
                usecols=["repo", "tool", "category", "present_at_first_snapshot", "removed_commit", "lifetime_days"])
S = pd.read_csv(D / "snapshots.csv", keep_default_na=False, usecols=["repo", "index", "date"])
H = H[[(t, c) in PRIMARY for t, c in zip(H.tool, H.category)]]
H = H[H.present_at_first_snapshot.astype(str) != "True"].copy()       # introduced issues only (baseline excluded)
H["removed"] = H.removed_commit != ""
H["days"] = H.lifetime_days.astype(float).clip(lower=0)

# window length in days per repository
S["d"] = pd.to_datetime(S.date, utc=True)
win = S.groupby("repo").d.agg(lambda x: (x.max() - x.min()).total_seconds() / 86400)


def km_curve(t, e):
    d = pd.DataFrame({"t": t, "e": e.astype(int)}).sort_values("t")
    s, n, pts = 1.0, len(d), [(0.0, 1.0)]
    for tt, g in d.groupby("t"):
        ev = g.e.sum()
        if ev:
            s *= 1 - ev / n
            pts.append((tt, s))
        n -= len(g)
    return pts


def rmst(t, e, tau):
    """restricted mean survival time up to tau (area under the Kaplan-Meier curve)"""
    if len(t) == 0 or tau <= 0:
        return np.nan
    pts = km_curve(np.asarray(t, float), np.asarray(e, bool)) + [(np.inf, None)]
    area = 0.0
    for (t0, s0), (t1, _) in zip(pts[:-1], pts[1:]):
        if t0 >= tau:
            break
        area += s0 * (min(t1, tau) - t0)
    return area


def holm(p):
    p = np.asarray(p, float); m = np.isfinite(p).sum(); out = np.full(len(p), np.nan)
    running = 0.0
    for rank, i in enumerate([i for i in np.argsort(p) if np.isfinite(p[i])]):
        running = max(running, min(1.0, (m - rank) * p[i])); out[i] = running
    return out


# ---------------------------------------------------------------- one row per matched pair
rows = []
for pr, g in RM.groupby("pair"):
    if set(g.group) != {"AI-declared", "Pre-AI"}:
        continue
    a = g[g.group == "AI-declared"].iloc[0]; b = g[g.group == "Pre-AI"].iloc[0]
    tau = float(min(win.get(a.repo, np.nan), win.get(b.repo, np.nan)))
    row = {"pair": pr, "ai_repo": a.repo, "preai_repo": b.repo,
           "ai_stars": int(info.loc[a.repo, "stars"]), "preai_stars": int(info.loc[b.repo, "stars"]),
           "tier": info.loc[a.repo, "tier"], "ai_window_days": round(win.get(a.repo, np.nan), 1),
           "preai_window_days": round(win.get(b.repo, np.nan), 1), "common_horizon_days": round(tau, 1)}
    for side, r in (("ai", a), ("preai", b)):
        h = H[H.repo == r.repo]
        row[f"{side}_rmst_days"] = rmst(h.days.values, h.removed.values, tau)
        for c in ["all"] + ATTRS:
            for m in ("intro_per_kloc", "density_mean", "removed_share"):
                row[f"{side}_{c}_{m}"] = r[f"{c}_{m}"]
    rows.append(row)
PD = pd.DataFrame(rows)
PD["stars10"] = (PD.ai_stars >= 10) & (PD.preai_stars >= 10)
PD.round(4).to_csv(R / "pair_differences.csv", index=False)

SETS = {"all pairs": PD, "both >= 10 stars": PD[PD.stars10], "strict-rule pairs (tier S)": PD[PD.tier == "S"]}
MAIN = [("all", "intro_per_kloc", "Introduced issues per KLOC"),
        ("all", "density_mean", "Mean issue density per KLOC"),
        ("all", "removed_share", "Share of introduced issues removed"),
        ("rmst", "days", "Restricted mean lifetime (days, common horizon)")]


def wtest(x, y):
    d = (np.asarray(x, float) - np.asarray(y, float))
    ok = np.isfinite(d); d = d[ok]; x = np.asarray(x, float)[ok]; y = np.asarray(y, float)[ok]
    out = {"n_pairs": len(d), "AI_declared_median": np.median(x) if len(x) else np.nan,
           "PreAI_median": np.median(y) if len(y) else np.nan, "median_difference": np.median(d) if len(d) else np.nan,
           "pairs_AI_lower": int((d < 0).sum()), "pairs_AI_higher": int((d > 0).sum()), "ties": int((d == 0).sum())}
    nz = d[d != 0]
    if len(nz) >= 2:
        w = stats.wilcoxon(nz, alternative="two-sided", method="exact" if len(nz) <= 50 else "approx")
        rk = stats.rankdata(np.abs(nz)); wp = rk[nz > 0].sum(); wm = rk[nz < 0].sum()
        out.update({"W": w.statistic, "p": w.pvalue, "rank_biserial_r": (wp - wm) / (wp + wm)})
    else:
        out.update({"W": np.nan, "p": np.nan, "rank_biserial_r": np.nan})
    return out


main, expl = [], []
for sname, P in SETS.items():
    block = []
    for c, m, label in MAIN:
        x, y = (P.ai_rmst_days, P.preai_rmst_days) if c == "rmst" else (P[f"ai_{c}_{m}"], P[f"preai_{c}_{m}"])
        block.append({"pair_set": sname, "measure": label, **wtest(x, y)})
    hp = holm([b["p"] for b in block])
    for b, h in zip(block, hp):
        b["p_holm"] = h
    main += block
    block = []
    for c in ATTRS:
        for m, label in (("intro_per_kloc", "introduced per KLOC"), ("density_mean", "mean density per KLOC")):
            block.append({"pair_set": sname, "attribute": c, "measure": label, **wtest(P[f"ai_{c}_{m}"], P[f"preai_{c}_{m}"])})
    hp = holm([b["p"] for b in block])
    for b, h in zip(block, hp):
        b["p_holm_within_exploratory"] = h
    expl += block
MT = pd.DataFrame(main).round(4); ET = pd.DataFrame(expl).round(4)
MT.to_csv(R / "main_tests.csv", index=False); ET.to_csv(R / "exploratory_tests.csv", index=False)

# ---------------------------------------------------------------- lifetimes in days, censoring and window lengths
H["group"] = H.repo.map(lambda r: "AI-declared" if info.loc[r, "group"] == "AI" else "Pre-AI")
H = H[H.repo.isin(set(PD.ai_repo) | set(PD.preai_repo))]
cz = []
for gname, h in H.groupby("group"):
    reps = PD.ai_repo if gname == "AI-declared" else PD.preai_repo
    w = win.reindex(reps)
    pts = km_curve(h.days.values, h.removed.values)
    med = next((t for t, s in pts if s <= 0.5), np.nan)
    cz.append({"group": gname, "introduced_issues": len(h), "removed": int(h.removed.sum()),
               "censored": int((~h.removed).sum()), "censored_share": round((~h.removed).mean(), 3),
               "km_median_days_pooled": round(med, 1) if np.isfinite(med) else "not reached",
               "window_days_median": round(w.median(), 1), "window_days_min": round(w.min(), 1), "window_days_max": round(w.max(), 1)})
pd.DataFrame(cz).to_csv(R / "censoring_by_group.csv", index=False)
PD[["pair", "ai_repo", "preai_repo", "ai_window_days", "preai_window_days", "common_horizon_days", "ai_rmst_days", "preai_rmst_days"]] \
    .round(1).to_csv(R / "lifetime_days.csv", index=False)

pd.set_option("display.width", 250)
print(f"== {TAG}: {len(PD)} pairs, {int(PD.stars10.sum())} with both >= 10 stars, {int((PD.tier == 'S').sum())} strict")
print(MT.to_string(index=False))
print(pd.DataFrame(cz).to_string(index=False))
