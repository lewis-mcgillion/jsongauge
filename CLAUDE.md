# jsongauge

A JSON Schema validator in pure Python. An unattended software factory builds it one ticket at a time.
This file is a map. The detail lives in `docs/`.

## The one command

`scripts/verify.sh` checks the dependency rules, compiles the package, runs the tests, and scans for secrets.
It creates `.venv` on first run. CI runs the same script in the required `verify` check.
A change is done only when it exits 0.

## Layout

- `jsongauge/` the package. `jsongauge/_api.py` holds the public entry point.
- `tests/` the tests, run with pytest.
- `docs/api.md` the public contract. Changing it is a breaking change.
- `docs/learnings/` lessons from earlier factory tickets. Search it for your ticket's key terms.
- `scripts/` the gates: `verify.sh` and the mutation test that CI runs on every pull request.

## How tickets work here

Each ticket comes from one case of the JSON Schema Test Suite. It quotes the schema and describes each instance.
The instances themselves are in hidden tests, which run against your change after you return it.
So implement what the specification says for the keywords in the ticket's schema, not only what the listed lines need.
A keyword you add must behave correctly for every JSON type, including the types it ignores.

## Rules

- Write a failing test first, then make it pass.
- Never delete or skip a test unless the ticket says so.
- The package uses the standard library only. Never add a dependency, and never import another validator.
- Never read from the network or the file system at validation time.
- Do not change the signature in `docs/api.md` unless the ticket says so.
- `scripts/mutation.sh` scores the functions you touched. A test that runs code without asserting on its result fails it.
- Do not edit `.github/`, `.claude/`, `CLAUDE.md`, `factory.config.json`, or `scripts/verify.sh`.
