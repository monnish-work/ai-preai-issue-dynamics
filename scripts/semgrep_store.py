"""semgrep_store.py - builds a de-duplicated copy of every Python file version in the analysed commits, so that
Semgrep can be re-run with the replication package's bundles once per distinct file version instead of once per
commit. Semgrep's rules are intra-file, so scanning each distinct (path, content) once gives the same findings as
scanning every commit. Paths keep their original form (rules with path filters, e.g. tests/, still apply).
Usage: python scripts/semgrep_store.py <out_dir>
Output: <out_dir>/store/<owner__repo>/<k>/<original path>, <out_dir>/store_index.csv (repo, snapshot, commit, path, k)"""
import subprocess, re, sys, csv
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1]); (OUT / "store").mkdir(parents=True, exist_ok=True)
EX = re.compile(r"(^|/)(build|dist|\.eggs|[^/]*\.egg-info|venv|\.venv|env|site-packages|node_modules|third_party|vendor)/")
S = pd.read_csv(ROOT / "data" / "derived_ext" / "snapshots.csv", usecols=["repo", "index", "commit"])
w = csv.writer(open(OUT / "store_index.csv", "w", newline="")); w.writerow(["repo", "snapshot", "commit", "path", "k"])
for repo, s in S.groupby("repo"):
    d = ROOT / "repos" / repo.replace("/", "__"); ks = {}
    for i, c in zip(s["index"], s.commit):
        for l in subprocess.run(["git", "-C", str(d), "ls-tree", "-r", c], capture_output=True, text=True, errors="replace").stdout.splitlines():
            meta, p = l.split("\t", 1)
            if not p.endswith(".py") or EX.search(p) or p.startswith('"'):
                continue
            b = meta.split()[2]
            if (p, b) not in ks:
                k = sum(1 for (pp, _) in ks if pp == p); ks[(p, b)] = k
                f = OUT / "store" / repo.replace("/", "__") / str(k) / p
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_bytes(subprocess.run(["git", "-C", str(d), "cat-file", "blob", b], capture_output=True).stdout)
            w.writerow([repo, int(i), c, p, ks[(p, b)]])
print("done")
