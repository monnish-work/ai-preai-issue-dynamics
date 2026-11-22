"""validation_by_group.py - tracker agreement with SonarQube's own issue tracking, reported by group, with the
reasons for disagreement by group. Usage: python scripts/validation_by_group.py <tag>
Input : results_<tag>/validation_{sonar_agreement,event_agreement,disagreement_reasons}.csv
Output: results_<tag>/v3/validation_by_group.csv, results_<tag>/v3/validation_reasons_by_group.csv"""
import sys, glob
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parent.parent
TAG = sys.argv[1] if len(sys.argv) > 1 else "ext"
R = ROOT / f"results_{TAG}"; (R / "v3").mkdir(parents=True, exist_ok=True)
st = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(str(ROOT / "data" / "study_repos_phase*.csv")))]).set_index("repo")
GL = {"AI": "AI-declared", "PreAI": "Pre-AI"}
a = pd.read_csv(R / "validation_sonar_agreement.csv"); e = pd.read_csv(R / "validation_event_agreement.csv")
m = a.merge(e, on="repo"); m["group"] = m.repo.map(st.group).map(GL)
rows = []
for g, d in m.groupby("group"):
    rows.append({"group": g, "repositories": len(d),
                 "identity_agreement_median_pct": round(d.agreement_pct.median(), 1),
                 "identity_agreement_IQR": f"{d.agreement_pct.quantile(.25):.1f}-{d.agreement_pct.quantile(.75):.1f}",
                 "identity_agreement_pooled_pct": round(100 * (1 - (d["merged_histories(>1 key)"].sum() + d["split_keys(>1 history)"].sum()) / d.sonar_keys.sum()), 1),
                 "event_agreement_median_pct": round(d.event_agreement_pct.median(), 1),
                 "event_agreement_IQR": f"{d.event_agreement_pct.quantile(.25):.1f}-{d.event_agreement_pct.quantile(.75):.1f}",
                 "repos_below_80pct_identity": int((d.agreement_pct < 80).sum())})
pd.DataFrame(rows).to_csv(R / "v3" / "validation_by_group.csv", index=False)
r = pd.read_csv(R / "validation_disagreement_reasons.csv"); r["group"] = r.repo.map(st.group).map(GL)
t = r.groupby(["group", "reason"]).n.sum().unstack(0).fillna(0).astype(int)
for g in t.columns:
    t[f"{g} share"] = (t[g] / t[g].sum()).round(3)
t.to_csv(R / "v3" / "validation_reasons_by_group.csv")
print(pd.DataFrame(rows).to_string(index=False)); print(t.to_string())
