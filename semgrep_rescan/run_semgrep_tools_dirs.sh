#!/bin/bash
# Second pass: the first pass ran inside the project's git folder, so Semgrep honoured the project's .gitignore,
# which lists "tools/" - every analysed file under a folder called tools/ was skipped. This re-scans those folders
# with --no-git-ignore (Semgrep's default .semgrepignore, e.g. for test folders, still applies as in the first pass).
set -e
cd "$(dirname "$0")"
export PATH="$HOME/.local/bin:$PATH"
CFG=(); for f in rules/semgrep_*.yml; do CFG+=(--config "$f"); done
DIRS=(); while IFS= read -r d; do DIRS+=("$d"); done < <(find store -type d -name tools -not -path '*/tools/*')
echo "==> Scanning ${#DIRS[@]} tools/ folders"
uvx --python 3.12 semgrep@1.178.0 scan "${CFG[@]}" --no-git-ignore --json --metrics=off --disable-version-check --quiet \
    --include='*.py' --timeout=60 -j 4 --output semgrep_tools.json "${DIRS[@]}"
echo "==> Done: $(python3 -c "import json;print(len(json.load(open('semgrep_tools.json'))['results']))") findings in semgrep_tools.json"
