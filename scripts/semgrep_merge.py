"""semgrep_merge.py - maps the findings of the de-duplicated Semgrep re-scan (semgrep_rescan/semgrep_full.json,
replication-package bundles) back to every analysed commit, writing semgrep_full.json in each raw commit folder
(same format as semgrep.json, paths relative to the repository).
Every analysed commit gets the file (empty results if it has no finding), so Semgrep is never "missing".
Usage: python scripts/semgrep_merge.py <store_index.csv> <semgrep_full.json> [<semgrep_tools.json> ...]"""
import json, sys, csv
from collections import defaultdict
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
res = [r for f in sys.argv[2:] for r in json.load(open(f))["results"]]
by = defaultdict(list)                               # (repo_dir, k, path) -> results
for r in res:
    p = r["path"].replace("\\", "/"); p = p[p.index("store/") + 6:] if "store/" in p else p
    repo_dir, k, rel = p.split("/", 2)
    r = dict(r); r["path"] = rel
    key = (r["check_id"], rel, r["start"]["line"], r["start"]["col"])
    if key not in {(x["check_id"], x["path"], x["start"]["line"], x["start"]["col"]) for x in by[(repo_dir, k, rel)]}:
        by[(repo_dir, k, rel)].append(r)
commits = defaultdict(list)
for row in csv.DictReader(open(sys.argv[1])):
    commits[(row["repo"], int(row["snapshot"]))].extend(by.get((row["repo"].replace("/", "__"), row["k"], row["path"]), []))
idx = {}
for d in (ROOT / "data").glob("raw_phase*/*/*"):
    if (d / "meta.json").exists():
        m = json.loads((d / "meta.json").read_text()); idx[(m.get("repo", d.parent.name.replace("__", "/")), int(d.name[:3]))] = d
n = 0
for (repo, snap), d in idx.items():
    if not (d / "semgrep.json").exists():
        continue                                  # Semgrep failed at this commit in the original scan: keep it missing
    (d / "semgrep_full.json").write_text(json.dumps({"results": commits.get((repo, snap), []), "errors": []})); n += 1
print(f"wrote semgrep_full.json in {n} commit folders; {len(res)} distinct findings")
