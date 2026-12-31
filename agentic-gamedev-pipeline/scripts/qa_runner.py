#!/usr/bin/env python3
"""Run the assigned independent QA suites once. See qa-runtime.md."""

import argparse
import json
import math
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE))

from ledger import assignment
from ledger.proof import mismatches
from ledger.snapshot import capture_files
from ledger.workflow import load, unique_fields
from ledger.workspace import (
    Workspace,
    digest,
    encode,
    fingerprint,
    hidden_or_link,
    normalize,
    require,
)
from qa_runtime import inputs

MIB = 1024 * 1024


def destination(ws, run, evidence):
    """Only add files to an existing, explicit evidence directory outside code areas."""
    rel = normalize(evidence)
    require(ws.allows(rel), "Evidence outside scope")
    folder = ws.root
    for part in rel.split("/"):
        folder /= part
        require(
            folder.is_dir()
            and not folder.is_symlink()
            and not hidden_or_link(folder.lstat())
            and not (folder / ".git").exists(),
            "Invalid evidence directory",
        )
    require(folder.resolve(strict=True) == folder, "Evidence redirected")
    with ws.connect() as db:
        tasks = load(db, run)["tasks"]
    for task in tasks.values():
        for area in task["areas"]:
            require(not folder.is_relative_to(ws.root / area), "Evidence inside candidate area")
    return folder


def capture(ws, work, adapter, sha, directory):
    require(adapter.is_absolute(), "Specify an absolute trusted adapter")
    path = adapter.resolve(strict=True)
    require(
        not path.is_relative_to(ws.root)
        and path.suffix == ".py"
        and path.is_file()
        and path.stat().st_nlink == 1,
        "Use a reviewed Python adapter outside the checkout",
    )
    with path.open("rb") as stream:
        source = stream.read(MIB + 1)
    require(len(source) <= MIB and digest(source) == sha, "Wrong or oversized adapter")
    (directory / "adapter.py").write_bytes(source)
    for name, raw in capture_files(ws, work["files"]):
        (directory / work["files"][name]).write_bytes(raw)


def worker_executable():
    # CPython 3.12 with -S can report the base prefix even for a venv launcher.
    # Launch the interpreter directly so Popen.pid still identifies the sender.
    if os.name == "nt" and sys.implementation.name == "cpython":
        launcher = Path(sys.executable)
        base = getattr(sys, "_base_executable", None)
        if (
            launcher.name.lower() == "python.exe"
            and launcher.parent.name.lower() == "scripts"
            and (launcher.parent.parent / "pyvenv.cfg").is_file()
            and base
            and Path(base).is_absolute()
            and Path(base) == Path(sys.base_prefix) / "python.exe"
            and Path(base).is_file()
        ):
            return base
    return sys.executable


def start(directory, sha):
    directory.mkdir()
    env = {k: os.environ[k] for k in ("SystemRoot", "WINDIR") if k in os.environ}
    for key in (
        "HOME",
        "USERPROFILE",
        "APPDATA",
        "LOCALAPPDATA",
        "XDG_CACHE_HOME",
        "XDG_CONFIG_HOME",
        "TEMP",
        "TMP",
        "TMPDIR",
    ):
        env[key] = str(directory)
    with directory.with_suffix(".out").open("xb") as output:
        return subprocess.Popen(
            [worker_executable(), "-ISB", str(HERE / "qa_runtime" / "worker.py"), sha],
            cwd=directory,
            env=env,
            stdin=subprocess.PIPE,
            stdout=output,
            stderr=subprocess.STDOUT,
        )


def stop(process):
    if process.poll() is None:
        process.kill()
    process.wait()
    process.stdin.close()


def receipt(work, check, job, pid, raw):
    reply = json.loads(raw.decode(), object_pairs_hook=unique_fields)
    require(
        isinstance(reply, dict)
        and set(reply) == {"ticket", "pid", "check", "actual"}
        and reply["ticket"] == job["ticket"]
        and type(reply["pid"]) is int
        and reply["pid"] == pid
        and reply["check"] == check,
        "Wrong worker or dispatch",
    )
    suite = work["suites"][check]
    cases = suite["cases"]
    actual = reply["actual"]
    require(isinstance(actual, dict) and set(actual) == set(cases), "Incomplete or extra cases")
    values = [actual[k] for k in cases]
    data = dict(
        id=check,
        candidate=work["candidate"],
        trial=work["trial"],
        assignment=work["assignment"],
        cases=cases,
        completed=True,
        total=len(cases),
        expected=suite["expected"] if len(cases) > 1 else suite["expected"][0],
        actual=values if len(cases) > 1 else values[0],
    )
    data["failed"] = mismatches(data, len(cases))
    proof = encode(data).encode()
    require(len(proof) <= MIB, "Oversized receipt")
    return ("FAIL" if data["failed"] else "PASS"), proof


def execute(worker, work, check, bundle, timeout, authorization):
    process, directory = worker
    job = dict(bundle, ticket=uuid.uuid4().hex, check=check, cases=work["suites"][check]["cases"])
    try:
        if authorization is not None:
            job["external"] = inputs.stage(authorization, check, directory)
        # A long write to a Windows stdin pipe can outlive communicate's timeout.
        # Pass only the digest through the pipe after staging the request.
        request = encode(job).encode()
        directory.with_suffix(".job").write_bytes(request)
        deadline = time.monotonic() + timeout
        process.communicate(digest(request).encode(), timeout=timeout)
        require(time.monotonic() <= deadline, "Worker timed out")
        require(process.returncode == 0, f"Worker exited with code {process.returncode}")
        with directory.with_suffix(".out").open("rb") as output:
            raw = output.read(2 * MIB + 1)
        require(len(raw) <= 2 * MIB, "Oversized worker response")
        status, proof = receipt(work, check, job, process.pid, raw)
        return dict(id=check, status=status, automated=True, sha256=digest(proof)), proof
    except subprocess.TimeoutExpired:
        return dict(id=check, status="BLOCKED", observation="Worker timed out"), None
    except (OSError, ValueError, RecursionError) as err:
        return dict(id=check, status="BLOCKED", observation=str(err)[:800]), None
    finally:
        stop(process)
        shutil.rmtree(directory)
        directory.with_suffix(".out").unlink()
        directory.with_suffix(".job").unlink(missing_ok=True)


def dispatch(ws, work, directory, sha, workers, reserve, timeout, authorization):
    bundle = dict(snapshot=str(directory), files=work["files"])
    checks = list(work["suites"])
    ready = []
    results = []

    def prepare(count):
        for _ in range(count):
            cwd = directory / uuid.uuid4().hex
            ready.append((start(cwd, sha), cwd))

    with ThreadPoolExecutor(workers) as pool:
        try:
            while checks:
                batch = checks[:workers]
                checks = checks[workers:]
                prepare(len(batch) - len(ready))
                require(
                    assignment.snapshot(ws, work["run"], work["task"]) == work,
                    "QA assignment changed",
                )
                futures = [
                    pool.submit(execute, worker, work, check, bundle, timeout, authorization)
                    for worker, check in zip(ready, batch, strict=True)
                ]
                ready.clear()
                # Only empty workers may overlap this batch. Never reuse an interpreter.
                try:
                    prepare(min(len(checks), reserve))
                except OSError:
                    reserve = 0  # Retry only on demand after this wave frees resources.
                results.extend(f.result() for f in futures)
        finally:
            for process, _ in ready:
                stop(process)
    return results


def run(
    ws,
    run,
    task,
    assigned,
    adapter,
    sha,
    evidence,
    *,
    workers=1,
    reserve=0,
    timeout=30,
    external=None,
    external_sha256=None,
):
    require(
        type(workers) is int
        and type(reserve) is int
        and 0 <= reserve <= workers
        and 1 <= workers <= 8 - reserve
        and math.isfinite(timeout)
        and 0 < timeout <= 3600,
        "Invalid worker, reserve or timeout limit",
    )
    work = assignment.snapshot(ws, run, task)
    require(assigned and work["assignment"] == assigned and work["suites"], "Wrong QA assignment")
    destination(ws, run, evidence)
    authorization = inputs.authorize(ws, work, sha, external, external_sha256)
    ticket = fingerprint([sha, external_sha256, uuid.uuid4().hex])
    with tempfile.TemporaryDirectory(prefix="qa-") as tmp:
        directory = Path(tmp)
        capture(ws, work, Path(adapter), sha, directory)
        assignment.claim(ws, work, ticket)
        results = dispatch(ws, work, directory, sha, workers, reserve, timeout, authorization)
    require(assignment.snapshot(ws, run, task) == work, "QA assignment changed")
    folder = destination(ws, run, evidence)
    reports = []
    for report, proof in results:
        if proof is not None:
            path = folder / (uuid.uuid4().hex + ".json")
            with path.open("xb") as stream:
                stream.write(proof)
            name = path.relative_to(ws.root).as_posix()
            require(ws.hash_file(name) == report["sha256"], "Evidence changed")
            report["files"] = [name]
        reports.append(report)
    assignment.seal(ws, work, ticket, reports)
    return dict(
        run=run,
        task=task,
        assignment=assigned,
        observed=work["candidate"],
        trial=work["trial"],
        rev=work["rev"],
        generation=work["generation"],
        adapter_sha256=sha,
        **({"external_sha256": external_sha256} if authorization is not None else {}),
        reports=reports,
        remaining=[k for k in work["checks"] if k not in work["suites"]],
    )


def main():
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ("root", "run", "task", "assignment", "adapter", "adapter-sha256", "evidence"):
        cli.add_argument("--" + name, required=True)
    cli.add_argument("--cache")
    cli.add_argument("--external", help="Absolute path of the approved external data manifest")
    cli.add_argument("--external-sha256", type=str.lower, help="Approved SHA-256 of that manifest")
    cli.add_argument("--include", action="append", default=[])
    cli.add_argument("--workers", type=int, default=1)
    cli.add_argument("--reserve", type=int, default=0)
    cli.add_argument("--timeout", type=float, default=30)
    args = cli.parse_args()
    try:
        ws = Workspace(args.root, args.cache, args.include, create=False)
        out = run(
            ws,
            args.run,
            args.task,
            args.assignment,
            args.adapter,
            args.adapter_sha256.lower(),
            args.evidence,
            workers=args.workers,
            reserve=args.reserve,
            timeout=args.timeout,
            external=args.external,
            external_sha256=args.external_sha256,
        )
        sys.stdout.buffer.write(encode(out).encode() + b"\n")
        return int(bool(out["remaining"]) or any(r["status"] != "PASS" for r in out["reports"]))
    except (
        OSError,
        ValueError,
        TypeError,
        KeyError,
        sqlite3.Error,
        subprocess.TimeoutExpired,
    ) as err:
        sys.stderr.buffer.write(encode({"error": str(err)}).encode() + b"\n")
        return 2


if __name__ == "__main__":
    sys.exit(main())
