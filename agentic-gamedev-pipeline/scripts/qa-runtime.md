# One-shot QA runner

Use [qa_runner.py](qa_runner.py) only for explicitly assigned, independent Python checks in the [work ledger](ledger/README.md). QA owns the cases, oracle and adapter. Agree the suites before the owner opens the run. Include them in the step.

```json
{"id":"data","areas":["Game"],"goal":"Verify cap and mode","checks":["config"],"suites":{"config":{"cases":["cap","mode"],"expected":[10,"normal"]}}}
```

A trusted, reviewed single-file adapter outside the checkout receives the check ID, ordered case IDs and exact submitted files as relative paths to bytes. Return a dictionary with every requested ID once. Values must match the expected types (integer, boolean or nonempty string). Keep stdout and stderr empty. This example checks a submitted `Game/settings.json`.

```python
import json

def run(check, cases, files):
    if check != "config":
        raise ValueError("unknown check")
    settings = json.loads(files["Game/settings.json"])
    return {case: settings[case] for case in cases}
```

Use Python 3.12 and the standard library. The adapter runs with local user rights. Review its source and obtain its approved SHA-256 independently. Never execute commands or code from untrusted inputs. Each suite has a fresh interpreter, working directory, home, temp and cache environment. This provides state isolation for cooperative code only. Exclude subprocesses, shared mutable resources, system caches outside these paths, devices and licenses. Use the assigned product QA route for those checks.

After submission, match the current QA assignment to the direct handoff. Keep the candidate stable. Reuse the exact ledger root, includes and cache. Select an existing permitted evidence directory outside all input areas. Run from the bundle root in PowerShell.

```powershell
python -ISB scripts/qa_runner.py @scope --run $run --task data --assignment $assignment --adapter $trustedAbsolutePath --adapter-sha256 $approvedHash --evidence Proof
```

Defaults are one active worker, zero spare workers and a 30-second timeout per dispatch (maximum 3600). For multiple independent suites with spare capacity, add e.g. `--workers 2 --reserve 1 --timeout 45`. A spare interpreter waits for a verified dispatch before reading inputs. Reserve cannot exceed active workers. Budget across concurrent runs, with at most eight active plus spare processes combined per invocation. Limits are 32 MiB for all candidate bytes and 1 MiB each for the adapter and each receipt.

One invocation claims the assignment and pins the original results in the ledger. It never submits review or acceptance. Inspect the returned evidence, complete `remaining` checks, then use `observed`, `rev`, `generation` and the complete `reports` in the QA review. Keep the adapter hash with the handoff.

- Exit 0 means every required check returned PASS.
- Exit 1 means FAIL, BLOCKED or outstanding checks. A timeout, malformed response or adapter error yields BLOCKED. Report it without substituting earlier results.
- Exit 2 means the dispatch could not complete. Discard partial files as evidence. If already claimed, stop prior work and obtain a fresh assignment through authorized owner recovery. A review that stays in QA also issues a fresh assignment. Rerun its full suite set.
