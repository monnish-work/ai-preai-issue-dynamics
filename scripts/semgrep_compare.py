"""semgrep_compare.py - checks the de-duplicated re-scan against the original per-commit scan: for the two bundles
used originally (p/python, p/security-audit) the findings per commit must be the same. Also counts what the extra
replication-package bundles add (security findings per group). Usage: python scripts/semgrep_compare.py
Output: results_ext/v3/semgrep_rescan_check.csv"""
import json, re, glob
from collections import Counter
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parent.parent
SEC = {"security"}


def norm_rule(c):
    return re.sub(r"^.*?(semgrep_[A-Za-z0-9_-]+\.|rules\.)", "", c, count=1)


def load(f, repo):
    out = set(); sec = set()
    for r in json.load(open(f)).get("results", []):
        p = r["path"].replace("\\", "/"); m = f"repos/{repo}/"; p = p[p.find(m) + len(m):] if m in p else p.lstrip("./")
        k = (norm_rule(r["check_id"]), p, r["start"]["line"])
        out.add(k)
        if str((r["extra"].get("metadata") or {}).get("category", "")).lower() in SEC:
            sec.add(k)
    return out, sec


rows = []
for d in sorted(glob.glob(str(ROOT / "data" / "raw_phase[CDE]" / "*" / "*"))):
    d = Path(d)
    if not (d / "semgrep.json").exists() or not (d / "semgrep_full.json").exists():
        continue
    m = json.loads((d / "meta.json").read_text()); repo = d.parent.name
    o, os_ = load(d / "semgrep.json", repo); n, ns = load(d / "semgrep_full.json", repo)
    orig_rules = {k[0] for k in o}
    n_same_rules = {k for k in n if k[0] in orig_rules}
    rows.append({"repo": m["repo"], "group": m["group"], "snapshot": int(d.name[:3]), "original": len(o), "original_security": len(os_),
                 "rescan_all": len(n), "rescan_security": len(ns), "original_found_again": len(o & n), "original_missing": len(o - n),
                 "security_added": len(ns - os_)})
R = pd.DataFrame(rows); R.to_csv(ROOT / "results_ext" / "v3" / "semgrep_rescan_check.csv", index=False)
print("commits compared", len(R), "| original findings found again:", R.original_found_again.sum(), "of", R.original.sum(),
      f"({100 * R.original_found_again.sum() / max(1, R.original.sum()):.2f} %)")
print(R.groupby("group")[["original_security", "rescan_security", "security_added"]].sum())
