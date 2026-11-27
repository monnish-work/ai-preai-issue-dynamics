# Update of 22 November: points raised after the repository review

This document answers the five points of the 22 November e-mail. Every number is in a CSV file under
`results_ext_paired/v3/` (AI-declaration windows, main result) or `results_ext/v3/` (whole history), produced by the
scripts named in each section. No repositories were added (40 pairs).

## 1. Star threshold: pairs where both repositories have at least 10 stars

26 of the 40 AI-declared repositories have fewer than 10 stars; every Pre-AI repository has at least 10. All tests
below are therefore reported for three pair sets: **all pairs**, **both ≥ 10 stars** (14 pairs; 12 in the
AI-declaration windows, because M9 and M41 have fewer than 5 analysed commits there) and **strict-rule pairs** (tier S).

## 2. Paired test and a small Holm family

`scripts/analyze_v3.py`. The pairs are matched, so each test is a **Wilcoxon signed-rank test on the pair differences**
(AI-declared minus Pre-AI; exact p-values; effect size = matched-pairs rank-biserial r, negative = lower in the
AI-declared repository). Holm is applied to **four main tests** only, on all four quality attributes together:
introduced issues per KLOC, mean issue density per KLOC, share of introduced issues removed, and restricted mean
lifetime in days (section 4). Per-attribute tests (4 attributes × introductions and density) form a separate,
exploratory family with its own Holm correction. The 40-test Mann–Whitney tables of version 3 are kept for
comparison (`results_*/v2/`).

**Main tests, AI-declaration windows** (`results_ext_paired/v3/main_tests.csv`)

| Measure | Pair set | Pairs | AI-declared median | Pre-AI median | Pairs with AI-declared lower | p | p (Holm, 4 tests) | r |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Introduced per KLOC | all | 34 | 14.2 | 41.9 | 24 | 0.010 | **0.029** | −0.50 |
| | ≥ 10 stars | 12 | 12.8 | 38.0 | 8 | 0.233 | 0.700 | −0.41 |
| | strict | 21 | 14.4 | 47.2 | 15 | 0.024 | 0.095 | −0.56 |
| Mean density per KLOC | all | 34 | 15.4 | 26.8 | 24 | 0.005 | **0.021** | −0.54 |
| | ≥ 10 stars | 12 | 17.8 | 24.3 | 8 | 0.677 | 0.700 | −0.15 |
| | strict | 21 | 17.4 | 21.5 | 14 | 0.203 | 0.609 | −0.32 |
| Share of introduced removed | all | 33 | 0.14 | 0.25 | 22 | 0.028 | 0.056 | −0.44 |
| | ≥ 10 stars | 12 | 0.15 | 0.22 | 8 | 0.129 | 0.518 | −0.51 |
| | strict | 21 | 0.19 | 0.26 | 12 | 0.321 | 0.641 | −0.26 |
| Restricted mean lifetime (days) | all | 33 | 203 | 188 | 14 | 0.400 | 0.400 | +0.17 |
| | ≥ 10 stars | 12 | 258 | 285 | 3 | 0.301 | 0.700 | +0.36 |
| | strict | 21 | 203 | 188 | 11 | 0.701 | 0.701 | −0.10 |

**Main tests, whole history** (`results_ext/v3/main_tests.csv`)

| Measure | Pair set | Pairs | AI-declared median | Pre-AI median | Pairs with AI-declared lower | p | p (Holm, 4 tests) | r |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Introduced per KLOC | all | 40 | 40.4 | 82.9 | 29 | 0.013 | 0.052 | −0.45 |
| | ≥ 10 stars | 14 | 39.0 | 73.5 | 10 | 0.058 | 0.232 | −0.58 |
| | strict | 25 | 48.5 | 80.0 | 18 | 0.114 | 0.454 | −0.37 |
| Mean density per KLOC | all | 40 | 16.9 | 28.5 | 26 | 0.050 | 0.149 | −0.36 |
| | ≥ 10 stars | 14 | 17.0 | 29.9 | 8 | 0.715 | 1.000 | −0.12 |
| Share of introduced removed | all | 40 | 0.32 | 0.41 | 22 | 0.112 | 0.224 | −0.29 |
| Restricted mean lifetime (days) | all | 40 | 239 | 245 | 20 | 0.984 | 0.984 | −0.00 |

Reading:
- With the paired test and the small family, **two main tests are significant after Holm in the AI-declaration
  windows** (introductions and density per KLOC, all pairs, r ≈ −0.5). Over the whole history the same direction holds
  but the smallest corrected p is 0.052.
- **With the star threshold the direction is unchanged** (AI-declared lower in 8 of 12 / 10 of 14 pairs, effect sizes
  similar for introductions: r = −0.41 and −0.58), **but no test is significant**: 12–14 pairs give little power. The
  difference in issue density largely disappears in the ≥ 10-star pairs (r = −0.12 to −0.15), so it is partly carried
  by the small, low-star AI-declared repositories.
- Per attribute (exploratory family, `exploratory_tests.csv`), the difference comes from **maintainability**
  (AI windows, all pairs: density 13.7 vs 24.5 per KLOC, Holm-within-family p = 0.023; introductions 12.0 vs 35.9,
  p = 0.057). Reliability, security and performance show no difference.

## 3. Tracker agreement with SonarQube, by group, and a check on the new repositories

`scripts/validation_by_group.py`, `results_*/v3/validation_by_group.csv`, `validation_reasons_by_group.csv`.

| Window | Group | Repos | Identity agreement, median (IQR) | Event agreement, median (IQR) | Repos below 80 % |
|---|---|---:|---|---|---:|
| Whole history | AI-declared | 40 | 93.1 % (82.7–96.7) | 93.7 % (84.6–98.3) | 6 |
| | Pre-AI | 40 | 77.6 % (69.8–85.4) | 73.4 % (60.6–81.3) | 24 |
| AI windows | AI-declared | 34 | 94.5 % (89.2–98.0) | 95.6 % (91.2–99.0) | 4 |
| | Pre-AI | 34 | 81.2 % (71.1–91.7) | 78.8 % (63.2–92.5) | 15 |

Why the groups differ: in Pre-AI repositories **65 % (whole history) and 76 % (AI windows) of the disagreements are
files that were renamed or moved**; the tracker follows the file through git, SonarQube's tracking does not and opens a
new issue. In AI-declared repositories renames are rarer (39 % and 30 % of their fewer disagreements). Pre-AI
histories are longer (median window 957 vs 405 days) and older projects are reorganised more often. The disagreement
is therefore mostly a property of SonarQube's tracking on reorganised code, not an error rate of the tracker — but it
means the two groups are not tracked with equal difficulty, and results that depend on issue identity (lifetimes,
removal shares) are less certain for Pre-AI repositories.

**Check on the new repositories** (`scripts/manual_check_new.py`, `results_ext/v3/manual_check_new_repos.csv` and
`.md`): 40 issue histories from M6–M41 (20 AI-declared, 20 Pre-AI; per group 6 removed by code change, 4 by file
deletion, 2 removed with the code still present, 4 still open, 4 followed across a rename or move). Each was compared
with the git history, independently of the analyzer output: flagged code present at introduction, present at every
commit where the issue is open, removal mechanism as stated, every path change a real rename or move. The 14 cases
where an automatic check did not pass (mostly SonarQube's commented-out-code rule, whose code snippet is empty) were
read by hand.

| Group | Checked | Fully correct | Read by hand |
|---|---:|---:|---:|
| AI-declared | 20 | 19 | 9 |
| Pre-AI | 20 | 20 | 5 |

Introduction, persistence and removal mechanism are correct for all 40. One identity error: in FennisRobert/EMerge a
function was duplicated and the tracker kept the old identity on the copy (two lifetimes swapped, counts unaffected) —
the "twins" case already described in TRACKER_VALIDATION.md. Two moves (a file split into a package, and a module
moved twice) are not detected by git as renames but the identical code did move, so the tracker is right. The strata
were chosen to cover each mechanism, so the sample shows that each mechanism works; it is not an estimate of an
overall error rate.

## 4. Lifetimes in days, with caution

`results_*/v3/censoring_by_group.csv`, `lifetime_days.csv`.

| Window | Group | Introduced issues | Censored | Window length, median (min–max) days |
|---|---|---:|---:|---|
| AI windows | AI-declared | 10,312 | 72.6 % | 213 (9–1,391) |
| | Pre-AI | 14,436 | 60.7 % | 801 (264–2,216) |
| Whole history | AI-declared | 24,257 | 58.9 % | 405 (25–3,660) |
| | Pre-AI | 31,062 | 57.9 % | 957 (255–2,809) |

Most lifetimes are censored, and the windows differ a lot in length, also within pairs (the Pre-AI partner is
analysed over the same sampled positions, which span more days). Lifetimes are therefore now reported as a
**restricted mean lifetime in days up to a horizon common to both repositories of a pair** (the shorter of the two
windows): each pair is compared over the same number of days. No difference is found (AI windows: 203 vs 188 days,
p = 0.40; whole history 239 vs 245, p = 0.98; also none in the ≥ 10-star or strict pairs).

Pooled Kaplan–Meier medians in days should not be interpreted: in both groups the curve crosses 0.5 at a single
mass-removal event (AI-declared: 161 issues of toruseo/UXsim removed together, mostly by deleting a file; Pre-AI: 52
issues of tdseher/addtag-project), which is why the pooled medians (518 and 837 days) are identical in both windows.
Lifetime results in commits (version 3) are kept but given less weight.

## 5. Inside AI-declared repositories: declared files against the other files

`scripts/declared_files.py`, `results_*/v3/declared_vs_other_tests.csv`, `declared_vs_other_by_repo.csv`,
`declared_files_per_commit.csv`. At every analysed commit each Python file is classed as declared (its content
matches the same declaration pattern used to select the repositories) or other. An issue belongs to the class of its
file at the commit where it was introduced. Test: Wilcoxon signed-rank inside each repository (declared vs other),
Holm over three main measures. Main set: repositories with at least 0.2 KLOC of declared and of other code.

| Window | Measure | Repos | Declared files, median | Other files, median | Repos with declared lower | p | p (Holm, 3) |
|---|---|---:|---:|---:|---:|---:|---:|
| Whole history | Introduced per KLOC | 27 | 64.8 | 36.8 | 12 | 0.239 | 0.477 |
| | Mean density per KLOC | 27 | 18.4 | 16.2 | 13 | 0.578 | 0.578 |
| | Share of introduced removed | 26 | 0.08 | 0.36 | 18 | 0.011 | **0.033** |
| AI windows | Introduced per KLOC | 28 | 8.7 | 14.1 | 14 | 0.567 | 1.000 |
| | Mean density per KLOC | 28 | 17.4 | 13.6 | 14 | 0.797 | 1.000 |
| | Share of introduced removed | 22 | 0.06 | 0.17 | 12 | 0.275 | 0.826 |

Reading: **declared files do not have more or fewer issues per KLOC than the other files of the same repository**
(14 of 28 repositories each way in the AI windows). Issues in declared files are **removed less often** (6–8 % vs
17–36 %), significant over the whole history. Part of this is exposure: over the whole history, issues in declared
files have fewer analysed commits left after their introduction (median 8 vs 15, p = 0.009), because declared files
tend to appear late. In the AI windows the exposure is similar (9 vs 7 commits) and the difference in removal is in
the same direction but not significant. Using all repositories with any declared code gives the same picture
(whole history: removed share p (Holm) = 0.004).

## 6. Semgrep with the replication-package bundles

Semgrep CE 1.178.0 was re-run with all the bundles of the replication package that apply to Python: `p/python`,
`p/security-audit`, `p/owasp-top-ten`, `p/cwe-top-25`, `p/secrets`, `p/insecure-transport`, `p/sql-injection`,
`p/command-injection`, `p/jwt`, `p/xss` (frozen copies with SHA-256 in `semgrep_rescan/rules/`; `p/java` does not
apply). Semgrep rules work inside one file, so instead of re-scanning 2,400 commits, every distinct version of every
analysed Python file (30,187 file versions; `scripts/semgrep_store.py`) was scanned once, keeping its original path,
and the findings were mapped back to every commit that contains that version (`scripts/semgrep_merge.py`). The
re-scan ran on macOS (`semgrep_rescan/run_semgrep_rescan.sh`, plus two short passes, `run_semgrep_tools_dirs.sh` and `run_semgrep_tools_dirs_capital.sh`, for folders named `tools/` and `Tools/`,
which the first pass skipped because of the project's own `.gitignore`).

Check (`scripts/semgrep_compare.py`, `results_ext/v3/semgrep_rescan_check.csv`): of the 8,694 findings of the
original per-commit scan, 8,602 (98.9 %) are found again; the other 92 are all in folders the tracker excludes
(`site-packages`), so the de-duplicated scan reproduces the original one exactly where it matters.

Effect of the extra bundles (`results_ext/v3/semgrep_full_bundles_counts.csv`; analysis in `results_ext_sgfull/`
and `results_ext_paired_sgfull/`):

| Window | Group | Security issue histories, 2 bundles | with all bundles | Introduced, 2 bundles | with all bundles |
|---|---|---:|---:|---:|---:|
| Whole history | AI-declared | 296 | 299 | 274 | 276 |
| | Pre-AI | 334 | 339 | 324 | 329 |
| AI windows | AI-declared | 234 | 237 | 122 | 124 |
| | Pre-AI | 201 | 204 | 92 | 92 |

The extra bundles add only two rules that fire (`insecure-urlretrieve`, `no-set-ciphers`) and 2–5 issue histories per
group: for Python code, `p/security-audit` already contains almost every security rule of the other bundles. All
results are unchanged: the four main tests are identical, and security still shows no difference between the groups
(AI windows, density per KLOC: 0.16 vs 0.13, p = 0.97; whole history 0.09 vs 0.15, p = 0.46). Our security results
are therefore comparable with the replication package; the remaining limitation is that security findings are rare
(about 100–300 introduced issues per group), so RQ3 has little power.

## What this changes in the conclusions

1. The direction of the main finding (fewer introductions and lower density per KLOC in AI-declared repositories,
   driven by maintainability) holds with the paired test, and two main tests now survive Holm in the AI windows.
2. It is **not robust to the star threshold**: with both repositories ≥ 10 stars the direction remains for
   introductions but no test is significant and the density difference mostly disappears. The comparison is therefore
   partly confounded by project size/popularity (and, as reported before, by developer experience and project age).
3. Lifetimes do not differ once windows are aligned in days; they are reported with caution because of heavy censoring.
4. Inside AI-declared repositories, declared files are not worse per KLOC; their issues are removed less often,
   partly because they are younger.
5. Security results do not change with the replication-package Semgrep bundles.
6. The tracker is less in agreement with SonarQube on Pre-AI repositories mostly because of file renames and moves
   that SonarQube does not follow; the check on 40 issues from the new repositories found one identity error.

## 7. Addendum of 26 November: introductions normalised by the amount of development

`scripts/analyze_effort.py`, `results_*/v3/effort_tests.csv`, `effort_by_repo.csv`, `effort_by_group.csv`.
Introductions per KLOC count all introductions in a window, but the windows contain very different amounts of
development: the per-commit rate divides by the sampled commits, which are the same within each pair, so it does not
correct for this. The introductions are now normalised by the development that actually took place between the first
and the last analysed commit of each window:

- **per KLOC per 100 real commits**: real commits = every non-merge commit in that range (`git rev-list --no-merges`);
- **per KLOC per year**: calendar length of the window;
- **per 1,000 changed Python lines**: lines added plus deleted in `.py` files in that range (`git log --numstat`,
  same excluded folders as for KLOC).

Amount of development per window (medians):

| Window | Group | Real non-merge commits | Changed Python lines | Years | Analysed commits |
|---|---|---:|---:|---:|---:|
| AI windows | AI-declared | 65 | 14,650 | 0.58 | 21 |
| | Pre-AI | 166 | 15,789 | 2.19 | 21 |
| Whole history | AI-declared | 171 | 27,144 | 1.11 | 30 |
| | Pre-AI | 223 | 31,382 | 2.62 | 30 |

Wilcoxon signed-rank on the matched pairs; Holm over the three normalisations (the unnormalised rate of section 2 is
shown for reference only):

| Window | Pair set | Measure | Pairs | AI-declared median | Pre-AI median | Pairs with AI-declared lower | p | p (Holm, 3) |
|---|---|---|---:|---:|---:|---:|---:|---:|
| AI windows | all | per KLOC (reference) | 34 | 14.2 | 41.9 | 24 | 0.010 | – |
| | | per KLOC per 100 real commits | 34 | 10.7 | 16.3 | 19 | 0.388 | 0.541 |
| | | per KLOC per year | 34 | 16.5 | 13.6 | 15 | 0.270 | 0.541 |
| | | per 1,000 changed lines | 34 | 6.9 | 12.0 | 21 | 0.129 | 0.388 |
| | ≥ 10 stars | per 1,000 changed lines | 12 | 8.2 | 11.6 | 8 | 0.569 | 1.000 |
| | strict | per 1,000 changed lines | 21 | 7.7 | 13.3 | 14 | 0.111 | 0.310 |
| Whole history | all | per KLOC (reference) | 40 | 40.4 | 82.9 | 29 | 0.013 | – |
| | | per KLOC per 100 real commits | 40 | 16.5 | 27.5 | 24 | 0.390 | 0.518 |
| | | per KLOC per year | 40 | 29.8 | 26.1 | 19 | 0.259 | 0.518 |
| | | per 1,000 changed lines | 40 | 9.0 | 14.7 | 27 | 0.007 | **0.021** |
| | ≥ 10 stars | per 1,000 changed lines | 14 | 9.0 | 14.3 | 9 | 0.194 | 0.388 |
| | strict | per 1,000 changed lines | 25 | 9.0 | 15.6 | 16 | 0.048 | 0.145 |

Reading:
- The per-year result in the AI windows reproduces the figure in the 25 November e-mail exactly (AI-declared lower in
  15 of 34 pairs, p = 0.27). Per 100 real commits over the whole history we also find 24 of 40 pairs, with p = 0.39
  (0.83 in the e-mail; the difference is probably in how the real commits are counted - here only the commits between
  the first and the last analysed commit, see `effort_by_repo.csv`).
- **Normalised by commits or by time, the difference in introductions disappears** in both windows and in every pair
  set. Most of the difference per KLOC therefore comes from the Pre-AI repositories having more development in their
  windows (2.5 times as many real commits in the AI windows), not from a lower rate per unit of development.
- **Normalised by changed lines, AI-declared repositories still introduce fewer issues** (9.0 vs 14.7 per 1,000 changed
  lines over the whole history, 27 of 40 pairs, Holm p = 0.021; same direction in the AI windows, 21 of 34 pairs, not
  significant, and in the ≥ 10-star and strict pairs, not significant). AI-declared commits are larger (about the same
  number of changed lines in far fewer commits), so per commit they introduce as many issues as Pre-AI commits but per
  changed line somewhat fewer.
- Conclusion: the main finding of version 4 (fewer introductions per KLOC) is **mostly explained by the amount of
  development** in the window. Only the per-changed-line rate keeps a difference, over the whole history; it is not
  robust to the star threshold or to the AI-declaration windows. Issue density (a snapshot measure, section 2) is not
  affected by this normalisation question.

## 8. Reproduction on macOS (26 November)

The whole pipeline (`./setup_mac.sh && ./run_pipeline.sh`: fresh clones of all repositories, tracking, every
analysis) was re-run on a MacBook (macOS, Python 3.12). Every main test table (`results_*/v2/repo_tests.csv`,
`results_*/v3/main_tests.csv`) is identical. Of 59,874 issue histories, 2 differ (one in R2U2/r2u2, one in
hitranonline/hapiest), which changes a few pooled counts in the last digit; the most likely cause is a different git
version (rename detection and the Windows-only sparse checkout used for r2u2 in the original scan). The result files
in the repository are those of the original run.
