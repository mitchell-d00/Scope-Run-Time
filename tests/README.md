# SCOPE Runtime tests

Install development tools from the repository root:

```bash
python -m pip install -e ".[dev]"
python -m pytest
```

The suite contains 67 tests:

| File | Coverage |
| --- | --- |
| `conftest.py` | Fresh deterministic candidates, constraints, falsifiers, runs, and traces |
| `test_scope_core.py` | Existing data-model and execution API checks (40 tests) |
| `test_regressions.py` | Drift timing, executable versus descriptive checks, triggered results, reporting, invalid inputs, and empty-candidate costs (27 tests) |

Fixtures are function-scoped: execution mutates candidates and falsifiers, so each
test receives its own objects. The basic fixture has one bounded candidate and one
candidate with an unlimited-capacity assumption. An executable cost falsifier
eliminates only the latter and records its name and reason.

Useful commands:

```bash
python -m pytest -m unit
python -m pytest -m integration
python -m pytest -m "not slow"
python -m pytest tests/test_regressions.py -v
python -m pytest --cov=scope_runtime --cov=scope_utils --cov-report=term-missing
```

Markers (`unit`, `integration`, `slow`, `edge_case`) are registered in
`pyproject.toml`. Some tests have multiple markers. There are no shell test runners
or CI workflows in this repository; invoke pytest directly.

Run both demos from the root when changing execution behavior:

```bash
python patched_demo.py
python example_scope_run.py
```

The executable demo should report `Candidates: 3 -> 1`. The descriptive example
should report three survivors and zero applied falsifiers. Demo checks inspect
declared text; they do not establish real-world validity.
