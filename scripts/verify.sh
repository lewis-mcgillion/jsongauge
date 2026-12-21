#!/usr/bin/env bash
# The one gate. CI runs this exact script, and so does every factory build.
# Exits nonzero on any failure. Creates .venv and installs the package on first run.
set -euo pipefail
cd "$(dirname "$0")/.."

PY="${PYTHON:-python3}"
if [ ! -x .venv/bin/python ]; then
  echo "== setup: .venv"
  "$PY" -m venv .venv
  .venv/bin/python -m pip install -q -e '.[test]'
fi

echo "== dependencies"
# The validator is the product: it must not wrap another one. No runtime dependency,
# pytest as the only test dependency, and no import from outside the standard library.
.venv/bin/python - <<'PY'
import ast
import pathlib
import sys
import tomllib

project = tomllib.loads(pathlib.Path("pyproject.toml").read_text())["project"]
problems = []
if project.get("dependencies", []) != []:
    problems.append(f"pyproject.toml: runtime dependencies are not allowed: {project['dependencies']}")
extras = project.get("optional-dependencies", {})
if extras != {"test": ["pytest>=8"]}:
    problems.append(f"pyproject.toml: optional dependencies must be exactly test = ['pytest>=8'], found {extras}")
allowed = set(sys.stdlib_module_names) | {"jsongauge"}
for path in sorted(pathlib.Path("jsongauge").rglob("*.py")):
    for node in ast.walk(ast.parse(path.read_text(), str(path))):
        if isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            names = [] if node.level else [node.module or ""]
        else:
            continue
        for name in names:
            if name.split(".")[0] not in allowed:
                problems.append(f"{path}:{node.lineno}: imports {name}, which is not in the standard library")
if problems:
    sys.exit("\n".join(problems))
PY

echo "== lint"
.venv/bin/python -m compileall -q jsongauge

echo "== test"
.venv/bin/python -m pytest -q -p no:cacheprovider tests

echo "== secrets"
pattern='(gh[pousr]_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{60,}|sk-ant-[a-z0-9]+-[A-Za-z0-9_-]{40,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----)'
if git ls-files -z | xargs -0 grep -EIln "$pattern" --; then
  echo "secret scan: the files above match a credential pattern" >&2
  exit 1
fi

echo "verify: ok"
