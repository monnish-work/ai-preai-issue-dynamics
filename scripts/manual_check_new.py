"""
manual_check_new.py - check of the tracker on the 35 new pairs (M6-M41), requested on 22 November.

A stratified random sample (seed 7) of 40 issue histories from the new repositories (20 AI-declared, 20 Pre-AI;
in each group: 6 removed by code change, 4 removed by file deletion, 2 removed while the code is still present,
4 still open, 4 followed across a file rename or move) is checked against the git history, independently of
the analyzer output that the tracker used:
  intro      the flagged code is in the file at the introduction commit; whether the same line already existed
             at the previous analysed commit (then the warning is new for another reason, e.g. a changed context)
  persist    the flagged code is present at every analysed commit where the tracker says the issue is open
  removal    at the removal commit the file is gone (file_deleted), the line is gone (code_changed) or the line
             is still there (code_still_present), as the tracker says
  moves      every path change of the history is a rename/move that git itself detects (git diff -M)
Cases where a check does not pass automatically are listed for reading by hand; the verdict after reading is
recorded in the column `verdict` (hand-checked cases are marked in `checked_by_hand`).

Usage: python scripts/manual_check_new.py   (needs the clones in repos/)
Output: results_ext/v3/manual_check_new_repos.csv, results_ext/v3/manual_check_new_repos.md
"""
import subprocess, glob
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "data" / "derived_ext"; R = ROOT / "results_ext" / "v3"; R.mkdir(parents=True, exist_ok=True)
st = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(str(ROOT / "data" / "study_repos_phase*.csv")))])
new = set(st[~st.match_id.isin(["M1", "M2", "M3", "M4", "M5"])].repo)
H = pd.read_csv(D / "issue_histories.csv", keep_default_na=False)
H = H[H.repo.isin(new) & (H.present_at_first_snapshot.astype(str) != "True")]
H = H[[(t, c) in {("sonarqube", "maintainability"), ("sonarqube", "reliability"), ("semgrep", "security"), ("ruff", "performance")}
       for t, c in zip(H.tool, H.category)]]
S = pd.read_csv(D / "snapshots.csv", keep_default_na=False, usecols=["repo", "index", "commit"])
SN = {(r, int(i)): c for r, i, c in zip(S.repo, S["index"], S.commit)}

strata = [("code_changed", 6), ("file_deleted", 4), ("code_still_present", 2), ("open", 4), ("moved", 4)]
pick = []
for g in ("AI", "PreAI"):
    h = H[H.group == g]
    for s, n in strata:
        if s == "open":
            c = h[h.removed_commit == ""]
        elif s == "moved":
            c = h[h.moved.astype(str) == "True"]
        else:
            c = h[(h.removal_mechanism == s) & (h.moved.astype(str) != "True")]
        c = c[~c.issue_id.isin([p.issue_id for p in pick])]
        for _, r in c.sample(min(n, len(c)), random_state=7).iterrows():
            r = r.copy(); r["stratum"] = s; pick.append(r)
P = pd.DataFrame(pick)
F = pd.read_csv(D / "findings.csv", keep_default_na=False, usecols=["repo", "snapshot", "issue_id", "path", "line", "code"])
F = F[F.issue_id.isin(set(P.issue_id))]


def git(repo, *a):
    return subprocess.run(["git", "-C", str(ROOT / "repos" / repo.replace("/", "__")), *a],
                          capture_output=True, text=True, errors="replace").stdout


def file_at(repo, commit, path):
    return git(repo, "show", f"{commit}:{path}")


def norm(s):
    return "".join(str(s).split())


rows = []
for _, r in P.iterrows():
    f = F[(F.issue_id == r.issue_id) & (F.repo == r.repo)].sort_values("snapshot")
    code = norm(f.code.iloc[0]) if len(f) else ""
    first = int(f.snapshot.iloc[0]); last = int(f.snapshot.iloc[-1])
    out = {"issue_id": r.issue_id, "group": r.group, "repo": r.repo, "stratum": r.stratum, "tool": r.tool, "rule": r.rule,
           "message": r.message[:90], "path_first": r.path_first, "path_last": r.path_last, "snapshots": f"{first}-{last}",
           "tracker_mechanism": r.removal_mechanism or "open"}
    # intro
    txt = file_at(r.repo, SN[(r.repo, first)], f.path.iloc[0])
    out["intro_code_found"] = bool(code) and code in norm(txt)
    prev = SN.get((r.repo, first - 1))
    pt = file_at(r.repo, prev, f.path.iloc[0]) if prev else ""
    out["line_existed_before"] = bool(code) and any(code in norm(x) for x in pt.splitlines())
    # persistence
    ok = [code in norm(file_at(r.repo, SN[(r.repo, int(s))], p)) for s, p in zip(f.snapshot, f.path)]
    out["persist_ok_share"] = round(sum(ok) / len(ok), 2) if ok else None
    # moves
    paths = list(dict.fromkeys(f.path))
    mv_ok = True
    for (s0, p0), (s1, p1) in zip(zip(f.snapshot, f.path), list(zip(f.snapshot, f.path))[1:]):
        if p0 != p1:
            ns = git(r.repo, "diff", "-M40%", "--name-status", SN[(r.repo, int(s0))], SN[(r.repo, int(s1))])
            mv_ok &= any(l.startswith("R") and l.split("\t")[1:3] == [p0, p1] for l in ns.splitlines())
    out["path_changes"] = len(paths) - 1; out["moves_confirmed_by_git"] = mv_ok if len(paths) > 1 else ""
    # removal
    if r.removed_commit:
        rem_snap = last + 1
        rc = SN.get((r.repo, rem_snap), r.removed_commit)
        ls = git(r.repo, "ls-tree", "-r", "--name-only", rc).splitlines()
        lp = f.path.iloc[-1]
        if lp not in ls:
            ns = git(r.repo, "diff", "-M40%", "--name-status", SN[(r.repo, last)], rc)
            ren = [l for l in ns.splitlines() if l.startswith("R") and l.split("\t")[1] == lp]
            obs = "file_renamed_then_changed" if ren else "file_deleted"
            if ren and code not in norm(file_at(r.repo, rc, ren[0].split("\t")[2])):
                obs = "code_changed"
            elif ren:
                obs = "code_still_present"
        else:
            obs = "code_still_present" if code in norm(file_at(r.repo, rc, lp)) else "code_changed"
        out["git_mechanism"] = obs
        out["removal_ok"] = obs == r.removal_mechanism
    else:
        out["git_mechanism"] = "open"; out["removal_ok"] = ""
    out["link_intro"] = f"https://github.com/{r.repo}/blob/{SN[(r.repo, first)]}/{f.path.iloc[0]}#L{f.line.iloc[0]}"
    out["link_removal"] = f"https://github.com/{r.repo}/commit/{r.removed_commit}" if r.removed_commit else ""
    rows.append(out)
V = pd.DataFrame(rows)
V["auto_pass"] = V.intro_code_found & (V.persist_ok_share == 1.0) & V.removal_ok.isin([True, ""]) & V.moves_confirmed_by_git.isin([True, ""])
V.to_csv(R / "manual_check_new_repos_auto.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 40)
print(V[["issue_id", "group", "repo", "stratum", "tool", "intro_code_found", "line_existed_before", "persist_ok_share",
         "moves_confirmed_by_git", "tracker_mechanism", "git_mechanism", "auto_pass"]].to_string(index=False))
print(V.groupby("group").auto_pass.agg(["sum", "size"]))
