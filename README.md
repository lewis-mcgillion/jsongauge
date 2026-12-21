# jsongauge

A JSON Schema validator in pure Python, with no dependencies.

After the first commit, which holds an empty skeleton and the gates, no person writes its code. An unattended software
factory builds it one ticket at a time, and the
[JSON Schema Test Suite](https://github.com/json-schema-org/JSON-Schema-Test-Suite) decides what the tickets are.

## Status

Not usable yet. The first commit knows no keywords, so every instance is valid. Each merged pull request adds the
behaviour of one test suite case. The closed issues are the record of what works.

## How it is built

1. A converter turns each case of the test suite into a ticket and a set of tests. The tests live in a private
   repository that the builder cannot read.
2. Before the factory opens a ticket, it runs that case's tests against `main`. If they pass already, it records the
   pass and opens no ticket. So every ticket here had a failing test when it was opened.
3. A model implements the ticket. It sees the schema and a description of each instance, never the instances.
4. A pull request merges only when every gate passes:
   - `verify`: `scripts/verify.sh`, which also rejects any dependency or any import from outside the standard library.
   - `mutation`: mutation tests on the functions the change touched.
   - `factory/holdout`: the case's hidden tests.
   - `factory/review`: a review by a model run that did not write the change.
   - `policy`: rules computed by code, such as which files a change may touch.

The test suite is public, and models have seen it in training. The hidden tests stop a build from editing or
special-casing the tests it is judged by. They do not make the answers secret.

## Use

```python
import jsongauge

jsongauge.is_valid({"type": "string", "maxLength": 3}, "abc")
```

The full contract is in [`docs/api.md`](docs/api.md).

## Develop

```bash
scripts/verify.sh
```

## License

MIT. See [`LICENSE`](LICENSE).
