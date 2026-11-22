#!/bin/bash
# run_semgrep_rescan.sh - re-runs Semgrep with the bundles of the replication package on every distinct Python file
# version of the analysed commits (macOS / Linux; needs internet). Writes semgrep_full.json next to this script.
set -e
cd "$(dirname "$0")"
mkdir -p rules
[ -d store ] || { echo "==> Unpacking the file store"; tar -xJf sg_store.tar.xz; }
command -v uv >/dev/null 2>&1 || [ -x "$HOME/.local/bin/uv" ] || { echo "==> Installing uv (gets Python 3.12 for Semgrep)"; curl -LsSf https://astral.sh/uv/install.sh | sh; }
export PATH="$HOME/.local/bin:$PATH"
cp -n semgrep_python.yml semgrep_security-audit.yml rules/ 2>/dev/null || true      # the two bundles already used, frozen copies
for b in owasp-top-ten cwe-top-25 secrets insecure-transport sql-injection command-injection jwt xss; do
  [ -s rules/semgrep_$b.yml ] || { echo "==> Downloading p/$b"; curl -sSfL -o rules/semgrep_$b.yml "https://semgrep.dev/c/p/$b"; }
done
shasum -a 256 rules/*.yml > rules/SHA256SUMS
CFG=(); for f in rules/semgrep_*.yml; do CFG+=(--config "$f"); done
uvx --python 3.12 semgrep@1.178.0 --version | tail -1 > semgrep_version.txt
echo "==> Semgrep $(cat semgrep_version.txt): scanning $(find store -name '*.py' | wc -l | tr -d ' ') files (about 15-40 minutes)"
uvx --python 3.12 semgrep@1.178.0 scan "${CFG[@]}" --json --metrics=off --disable-version-check --quiet \
    --include='*.py' --timeout=60 -j 4 --output semgrep_full.json store
echo "==> Done: $(python3 -c "import json;print(len(json.load(open('semgrep_full.json'))['results']))") findings in semgrep_full.json"
