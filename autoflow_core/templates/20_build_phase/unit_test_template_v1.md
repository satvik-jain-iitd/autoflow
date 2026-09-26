# Unit Test Template — v1.0

> Per-TUC test with mock inputs and pass/fail assertions.
> `deploy_benchmark_v9.py` consumes the mock payload + assertions.

---

**TUC ID:** `{{TUC_ID}}`
**TUC Name:** `{{TUC_Name}}`
**Test Version:** `v{{X}}`

## Mock Trigger Payload

```json
{
  "trigger": "{{trigger_type}}",
  "payload": {
    "field_1": "sample_value_1",
    "field_2": "sample_value_2"
  }
}
```

## Expected Node-by-Node Output

| Step | Node | Expected Output | Type |
|---|---|---|---|
| 1 | {{NodeName}} | {{Describe expected output}} | Success / Error |
| 2 | {{NodeName}} | {{Describe expected output}} | Success / Error |

## Success Assertions

- [ ] `{{assertion_expression}}` — e.g., `$json.email.to === "lead@example.com"`
- [ ] `{{assertion_expression}}`
- [ ] `{{assertion_expression}}`

## Failure Assertions

- [ ] When `{{field}}` is missing → workflow skips item (doesn't fail)
- [ ] When `{{field}}` is malformed → workflow logs error + continues
- [ ] When rate limited (429) → retries & succeeds within 3 attempts

## Edge Cases

| Edge Case | Input | Expected Behaviour |
|---|---|---|
| Empty payload | `{}` | Skip, no error |
| Missing required field | `{"name": "test"}` (no email) | Skip with log |
| Rate-limited | Inject 429 mock response | Retry 3x, succeed |
| Auth expired | Inject 401 mock response | Stop, notify error workflow |

## Test Data Location

`clients/{{ClientCode}}/build_artifacts/unit_tests/ut_{{TUC_ID}}_{{ClientCode}}_v1.json`

## Run Command

```bash
python3 autoflow_core/engine/run_unit_test.py {{TUC_ID}}
```

---

_Master template: `autoflow_core/templates/20_build_phase/unit_test_template_v1.md`_
_Last validated against engine v9 — 2026-05-19_
