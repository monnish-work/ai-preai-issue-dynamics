"""
analyze_effort.py - introductions normalised by the amount of development in each window (25 November request).

The per-commit rate of version 3 divides by the sampled commits, which are the same in both repositories of a pair,
so it cannot correct for Pre-AI repositories having longer and more active histories. Here introductions are
normalised by the development that actually happened between the first and the last analysed commit of each window:
  per_kloc_per_100_commits : introduced issues / mean KLOC / (real non-merge commits in the window / 100)
  per_kloc_per_year        : introduced issues / mean KLOC / (window length in years)
  per_1000_changed_lines   : introduced issues / (Python lines added + deleted in the window / 1,000)
Real commits: git rev-list --no-merges first..last (every non-merge commit reachable from the last analysed commit
and not from the first one). Changed lines: git log --no-merges --numstat over the same range, .py files only,
excluded folders (build, vendor, ...) left out, as for KLOC.
Tests: Wilcoxon signed-rank on the matched pairs; Holm over the three normalisations; pair sets as in analyze_v3.py.

Usage:  python scripts/analyze_effort.py <tag>     (ext = whole history, ext_paired = AI-declaration windows)
Output: results_<tag>/v3/effort_by_repo.csv, effort_tests.csv
"""
import re, subprocess, sys, glob
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parent.parent
TAG = sys.argv[1] if len(sys.argv) > 1 else "ext"
R = ROOT / f"results_{TAG}" / "v3"; R.mkdir(parents=True, exist_ok=True)
EX = re.compile(r"(^|/)(build|dist|\.eggs|[^/]*\.egg-info|venv|\.venv|env|site-packages|node_modules|third_party|vendor)/")
st = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(str(ROOT / "data" / "study_repos_phase*.csv")))])
st["tier"] = st.get("tier", pd.Series(index=st.index, dtype=object)).fillna("S")
info = st.set_index("repo")
RM = pd.read_csv(ROOT / f"results_{TAG}" / "v2" / "repo_measures.csv")
S = pd.read_csv(ROOT / "data" / f"derived_{TAG}" / "snapshots.csv", usecols=["repo", "index", "commit", "date"])


def git(repo, *a):
    return subprocess.run(["git", "-C", str(ROOT / "repos" / repo.replace("/", "__")), *a],
                          capture_output=True, text=True, errors="replace").stdout


rows = []
for repo, s in S.groupby("repo"):
    s = s.sort_values("index"); first, last = s.commit.iloc[0], s.commit.iloc[-1]
    n_commits = int(git(repo, "rev-list", "--count", "--no-merges", f"{first}..{last}").strip() or 0)
    churn = 0
    for l in git(repo, "log", "--no-merges", "--numstat", "--format=", f"{first}..{last}", "--", "*.py").splitlines():
        p = l.split("\t")
        if len(p) == 3 and p[0] != "-" and not EX.search(p[2]):
            churn += int(p[0]) + int(p[1])
    d = pd.to_datetime(s.date, utc=True); years = (d.max() - d.min()).total_seconds() / 86400 / 365.25
    rows.append({"repo": repo, "real_commits": n_commits, "changed_py_lines": churn, "window_years": round(years, 3)})
E = pd.DataFrame(rows).merge(RM[["repo", "group", "pair", "analysed_commits", "mean_kloc", "all_introduced"]], on="repo")
E["per_kloc_per_100_commits"] = E.all_introduced / E.mean_kloc / (E.real_commits / 100)
E["per_kloc_per_year"] = E.all_introduced / E.mean_kloc / E.window_years
E["per_1000_changed_lines"] = E.all_introduced / (E.changed_py_lines / 1000)
E = E.replace([np.inf, -np.inf], np.nan)
E.round(4).to_csv(R / "effort_by_repo.csv", index=False)

pairs = []
for pr, g in E.groupby("pair"):
    if set(g.group) == {"AI-declared", "Pre-AI"}:
        a = g[g.group == "AI-declared"].iloc[0]; b = g[g.group == "Pre-AI"].iloc[0]
        pairs.append({"pair": pr, "ai": a, "pre": b, "stars10": info.loc[a.repo, "stars"] >= 10 and info.loc[b.repo, "stars"] >= 10,
                      "tier": info.loc[a.repo, "tier"]})


def holm(p):
    p = np.asarray(p, float); m = np.isfinite(p).sum(); out = np.full(len(p), np.nan); run = 0.0
    for rank, i in enumerate([i for i in np.argsort(p) if np.isfinite(p[i])]):
        run = max(run, min(1.0, (m - rank) * p[i])); out[i] = run
    return out


MEAS = [("all_introduced_per_kloc", "Introduced per KLOC (version 4, for reference)"),
        ("per_kloc_per_100_commits", "Introduced per KLOC per 100 real commits"),
        ("per_kloc_per_year", "Introduced per KLOC per year"),
        ("per_1000_changed_lines", "Introduced per 1,000 changed Python lines")]
E["all_introduced_per_kloc"] = E.all_introduced / E.mean_kloc
for p in pairs:
    p["ai"] = E[E.repo == p["ai"].repo].iloc[0]; p["pre"] = E[E.repo == p["pre"].repo].iloc[0]
out = []
for sname, sel in (("all pairs", lambda p: True), ("both >= 10 stars", lambda p: p["stars10"]), ("strict-rule pairs (tier S)", lambda p: p["tier"] == "S")):
    P = [p for p in pairs if sel(p)]
    blk = []
    for col, label in MEAS:
        x = np.array([p["ai"][col] for p in P], float); y = np.array([p["pre"][col] for p in P], float)
        ok = np.isfinite(x) & np.isfinite(y); x, y = x[ok], y[ok]; d = x - y; nz = d[d != 0]
        r = {"pair_set": sname, "measure": label, "n_pairs": len(d), "AI_declared_median": np.median(x), "PreAI_median": np.median(y),
             "pairs_AI_lower": int((d < 0).sum()), "pairs_AI_higher": int((d > 0).sum())}
        if len(nz) >= 2:
            w = stats.wilcoxon(nz, method="exact" if len(nz) <= 50 else "approx"); rk = stats.rankdata(np.abs(nz))
            r.update(W=w.statistic, p=w.pvalue, rank_biserial_r=(rk[nz > 0].sum() - rk[nz < 0].sum()) / rk.sum())
        blk.append(r)
    hp = holm([b["p"] if col != "all_introduced_per_kloc" else np.nan for b, (col, _) in zip(blk, MEAS)])
    for b, h in zip(blk, hp):
        b["p_holm_3_normalisations"] = h
    out += blk
T = pd.DataFrame(out).round(4); T.to_csv(R / "effort_tests.csv", index=False)
g = E.groupby("group")[["real_commits", "changed_py_lines", "window_years", "analysed_commits"]].median()
g.to_csv(R / "effort_by_group.csv")
pd.set_option("display.width", 250)
print(f"== {TAG}"); print(g); print(T.to_string(index=False))
