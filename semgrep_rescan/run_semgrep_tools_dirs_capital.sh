#!/bin/bash
# Third pass (run after run_semgrep_tools_dirs.sh): folders named Tools/TOOLS, which macOS also ignored because
# it does not distinguish letter case in .gitignore.
# Second pass: the first pass ran inside the project's git folder, so Semgrep honoured the project's .gitignore,
# which lists "tools/" - every analysed file under a folder called tools/ was skipped. This re-scans those folders
# with --no-git-ignore (Semgrep's default .semgrepignore, e.g. for test folders, still applies as in the first pass).
set -e
cd "$(dirname "$0")"
export PATH="$HOME/.local/bin:$PATH"
CFG=(); for f in rules/semgrep_*.yml; do CFG+=(--config "$f"); done
DIRS=(); while IFS= read -r d; do DIRS+=("$d"); done < <(find store -type d -iname tools -not -name tools -not -ipath '*/tools/*')
echo "==> Scanning ${#DIRS[@]} tools/ folders"
uvx --python 3.12 semgrep@1.178.0 scan "${CFG[@]}" --no-git-ignore --json --metrics=off --disable-version-check --quiet \
    --include='*.py' --timeout=60 -j 4 --output semgrep_tools2.json "${DIRS[@]}"
echo "==> Done: $(python3 -c "import json;print(len(json.load(open('semgrep_tools2.json'))['results']))") findings in semgrep_tools2.json"
