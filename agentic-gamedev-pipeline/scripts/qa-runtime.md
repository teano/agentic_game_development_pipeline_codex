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

Use Python 3.12 and the standard library. On Windows prefer base CPython or a standard venv `Scripts/python.exe`. The latter starts the verified base interpreter directly. For base `pythonw.exe`, supply explicit stdout and stderr handles. Before claiming the assignment, the dispatcher starts the first workers without giving them a job. Each has 10 seconds to report its own PID. A redirecting launcher such as a renamed venv launcher or venv `pythonw.exe` fails the PID check. Retry with a supported interpreter on the same unclaimed assignment. Every subsequent worker must also identify itself. Each reply must still match the launched PID, unique ticket and check.

The adapter runs with local user rights. Review its source and obtain its approved SHA-256 independently. Never execute commands or code from inputs. Each suite has a fresh interpreter, working directory, home, temp and cache environment. This isolates cooperative code only. Exclude subprocesses, live checkout reads, direct cache access, shared writable resources, ports, devices and licenses. Use the assigned product QA route for those checks.

After submission, match the current QA assignment to the direct handoff. Keep the candidate stable. Reuse the exact ledger root, includes and cache. Select an existing permitted evidence directory outside all input areas. Run from the bundle root in PowerShell.

```powershell
python -ISB scripts/qa_runner.py @scope --run $run --task data --assignment $assignment --adapter $trustedAbsolutePath --adapter-sha256 $approvedHash --evidence Proof
```

Defaults are one active worker, zero spare workers and a 30-second timeout per dispatch (maximum 3600). For multiple independent suites with spare capacity, add e.g. `--workers 2 --reserve 1 --timeout 45`. A spare interpreter waits for a verified dispatch before reading inputs. Reserve cannot exceed active workers. Budget across concurrent runs, with at most eight active plus spare processes combined per invocation. Limits are 32 MiB for all candidate bytes and 1 MiB each for the adapter and each receipt.

## Optional read-only external data

For already authorized inputs, add `--external $absoluteManifestPath --external-sha256 $approvedManifestHash`. Keep the manifest (up to 1 MiB) and named regular files together in a dedicated local directory outside the checkout and ledger. Approve the path and manifest hash independently for **this assignment and adapter**. Use expected SHA-256 values from an authoritative source or an independent recomputation for the exact inputs and configuration. A cache key or a digest taken from the unchecked cache supplies no such assurance. Keep answer keys and expected test results out of adapter inputs.

```json
{"assignment":"<current assignment>","adapter_sha256":"<approved adapter SHA-256>","suites":{"config":{"defaults.json":"<approved data SHA-256>"}}}
```

List every assigned suite. Use `{}` for a suite with no external input. Use unique plain filenames, no links or subdirectories, and lowercase SHA-256. A repeated filename must have the same spelling and content. For this mode require `def run(check, cases, files, *, external)`. The dispatcher checks the specified bytes for each suite (up to 500 files and 32 MiB per suite). The worker verifies its private copy again and passes only that suite's name-to-bytes mapping in `external`. Use those bytes directly, e.g. `json.loads(external["defaults.json"])`. Check their meaning against the primary inputs where applicable. Raise on missing or inconsistent data. Never fall back to a live cache.

Invalid authorization stops before the claim. Missing, linked, oversized or altered external data blocks the affected suite without a machine verdict. The runner never repairs or deletes the source. Keep its approved version available through review. The timeout covers worker execution, excluding local input preparation. Route time-limited leases or potentially blocking external services through their own controlled QA process.

The dispatcher rechecks the claimed assignment, any live authority and the approved manifest before reading each external file, releasing a job and writing each receipt. It verifies the manifest again before sealing. A missing or changed manifest aborts the dispatch. Use owner recovery for a durable revocation. A check cannot recall bytes already released or atomically stop an in-flight read. Use a provider that enforces access at the source when that guarantee is required.

## Review and recovery

One invocation claims the assignment and pins the original results in the ledger. It never submits review or acceptance. Inspect the returned evidence, complete `remaining` checks, then use `observed`, `rev`, `generation` and the complete `reports` in the QA review.

Retain the complete dispatcher response, including `adapter_sha256` and any `external_sha256`, with the approved adapter, manifest and source evidence for independent acceptance. The ledger pins the suite verdicts and receipt hashes. It cannot reconstruct these approvals. Match both hashes to the approved material. For the exact check and trial compare the receipt's ordered `cases`, `expected` and `actual` to independent observations. Follow the [ledger acceptance contract](ledger/README.md).

- Exit 0 means every required check returned PASS.
- Exit 1 means FAIL, BLOCKED or outstanding checks. A timeout, malformed response or adapter error yields BLOCKED. Report it without substituting earlier results.
- Exit 2 means the dispatch could not complete. Discard partial files as evidence. If already claimed, stop prior work and obtain a fresh assignment through authorized owner recovery. A review that stays in QA also issues a fresh assignment. Rerun its full suite set.

The dispatcher closes idle workers' input, terminates stalled workers and waits for exit before removing their private files. It retries transient Windows sharing violations. If exit cannot be confirmed or cleanup still fails, treat the reported temporary directory as sensitive. Verify exit and resolve the lock before authorized removal. No results are sealed on this path.

After a failure or interruption verify that previous work has stopped and pending effects have settled. A stopped process alone cannot establish resource readiness. Keep affected resources blocked until their owner verifies recovery. Restore damaged inputs only within authority from a clean source. For each new assignment obtain a newly approved manifest and recheck all suites, including earlier passes. Never transfer an old approval or verdict.
