#!/usr/bin/env bash
# Подключение: скопируйте или symlink в .git/hooks/pre-commit и сделайте исполняемым.
#   cp pre-commit-secret-scan.sh .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit
# URL API (по умолчанию локальный docker-compose):
#   export SECRET_SCANNER_URL=http://127.0.0.1:8000

set -euo pipefail

BASE_URL="${SECRET_SCANNER_URL:-http://127.0.0.1:8000}"
REPO_ROOT="$(git rev-parse --show-toplevel 2>/dev/null || true)"
if [[ -z "${REPO_ROOT}" ]]; then
  echo "secret-scan: не git-репозиторий" >&2
  exit 0
fi

cd "$REPO_ROOT"

DIFF="$(git diff --cached --unified=0 2>/dev/null || true)"
if [[ -z "${DIFF// }" ]]; then
  exit 0
fi

export BASE_URL DIFF REPOSITORY_ID="${REPO_ROOT}"
python3 - <<'PY'
import json, os, sys, urllib.error, urllib.request

base = os.environ["BASE_URL"].rstrip("/")
diff = os.environ["DIFF"]
repo = os.environ.get("REPOSITORY_ID", "")
sha = ""
try:
    import subprocess

    sha = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], text=True, stderr=subprocess.DEVNULL
    ).strip()
except Exception:
    pass

body = {"diff": diff, "repository_id": repo or None, "commit_sha": sha or None}
req = urllib.request.Request(
    f"{base}/api/v1/diff/scan",
    data=json.dumps(body).encode("utf-8"),
    headers={"Content-Type": "application/json"},
    method="POST",
)
try:
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.load(r)
except urllib.error.HTTPError as e:
    print(e.read().decode("utf-8", errors="replace"), file=sys.stderr)
    sys.exit(2)
except urllib.error.URLError as e:
    print(f"secret-scan: не удалось достучаться до {base}: {e}", file=sys.stderr)
    sys.exit(2)

if data.get("passed"):
    sys.exit(0)

print("secret-scan: в индексированном diff найдены возможные секреты:", file=sys.stderr)
for f in data.get("findings") or []:
    rid = f.get("rule_id", "?")
    sev = f.get("severity", "?")
    line = f.get("line_number")
    mt = f.get("matched_text", "")
    print(f"  [{sev}] {rid} line={line} …{mt}…", file=sys.stderr)
sys.exit(1)
PY
