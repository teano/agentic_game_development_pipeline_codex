"""Private one-shot worker. Only the trusted dispatcher writes its input pipe."""

import hashlib
import json
import os
import sys
from pathlib import Path


def checked(path, expected):
    value = path.read_bytes()
    if hashlib.sha256(value).hexdigest() != expected:
        raise ValueError("QA input changed")
    return value


def main():
    # No test, adapter code or candidate before dispatch. The trusted adapter
    # digest comes from the launching QA process, never from a job file.
    (adapter_sha,) = sys.argv[1:]
    # Publish atomically in the unique, empty working directory. EOF cancels
    # an unassigned worker, including one behind a redirecting venv launcher.
    pending = Path(".qa-starting")
    pending.write_bytes(str(os.getpid()).encode("ascii"))
    pending.replace("ready")
    request_sha = sys.stdin.buffer.read().decode("ascii")
    if not request_sha:
        return
    job = json.loads(checked(Path(".qa-request"), request_sha))
    root = Path(job["snapshot"])
    source = checked(root / "adapter.py", adapter_sha)
    files = {path: checked(root / sha, sha) for path, sha in job["files"].items()}
    kwargs = {}
    if "external" in job:
        kwargs["external"] = {
            name: checked(Path.cwd() / sha, sha) for name, sha in job["external"].items()
        }
    # The reviewed adapter is the only executable supplied by the caller.
    namespace = {"__name__": "qa_adapter"}
    exec(compile(source, "qa_adapter.py", "exec"), namespace)
    actual = namespace["run"](job["check"], tuple(job["cases"]), files, **kwargs)
    if type(actual) is not dict or any(type(k) is not str for k in actual):
        raise ValueError("Return a dict of case IDs to actual values")
    reply = dict(ticket=job["ticket"], pid=os.getpid(), check=job["check"], actual=actual)
    sys.stdout.buffer.write(json.dumps(reply, ensure_ascii=False, allow_nan=False).encode())


if __name__ == "__main__":
    main()
