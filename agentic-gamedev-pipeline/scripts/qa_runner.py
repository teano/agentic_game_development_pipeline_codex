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
from contextlib import ExitStack, contextmanager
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
from qa_runtime.launcher import wait_redirect, worker_executable

MIB = 1024 * 1024
START_TIMEOUT = 10
LAUNCHER_EXIT_TIMEOUT = 8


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
    with assignment.hold_current(ws, work, None, "stage"):
        with path.open("rb") as stream:
            source = stream.read(MIB + 1)
        require(len(source) <= MIB and digest(source) == sha, "Wrong or oversized adapter")
        (directory / "adapter.py").write_bytes(source)
        for name, raw in capture_files(ws, work["files"]):
            (directory / work["files"][name]).write_bytes(raw)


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
    with (directory / ".qa-response").open("xb") as output:
        return subprocess.Popen(
            [worker_executable(), "-ISB", str(HERE / "qa_runtime" / "worker.py"), sha],
            cwd=directory,
            env=env,
            stdin=subprocess.PIPE,
            stdout=output,
            stderr=subprocess.STDOUT,
        )


def confirm_worker(process, directory):
    """Check the actual worker, not a separate probe or a launcher name."""
    deadline = time.monotonic() + START_TIMEOUT
    ready = directory / "ready"
    while True:
        require(
            process.poll() is None,
            f"QA worker {process.args[0]} exited at startup ({process.returncode})",
        )
        try:
            with ready.open("rb") as stream:
                pid = stream.read(32)
            break
        except (FileNotFoundError, PermissionError) as err:
            if time.monotonic() >= deadline:
                raise ValueError(f"QA worker startup timed out: {process.args[0]}: {err}") from err
            time.sleep(0.01)
    require(
        pid == str(process.pid).encode("ascii"),
        f"Unsupported QA launcher {process.args[0]}: PID mismatch "
        f"(launched {process.pid}, worker {pid.decode('ascii', 'replace')}). "
        "Use base CPython or standard venv python.exe",
    )
    require(process.poll() is None, "QA worker exited before dispatch")


def stop(process, confirmed=True):
    # On a PID mismatch the launcher may still be waiting for its child.
    # Let that child exit on EOF before considering forced termination.
    try:
        if not process.stdin.closed:
            process.stdin.close()
            process.wait(timeout=2 if confirmed else LAUNCHER_EXIT_TIMEOUT)
            return
    except (OSError, subprocess.TimeoutExpired):
        pass
    if process.poll() is None:
        process.kill()
        process.wait(timeout=5)
        if not confirmed:
            raise OSError(f"Cannot confirm worker exit behind launcher {process.pid}")
        return
    process.wait(timeout=5)


def cleanup(directory):
    delays = iter((0.05, 0.15, 0.4))
    while True:
        try:
            shutil.rmtree(directory)
            return
        except OSError as err:
            delay = next(delays, None)
            if delay is None or getattr(err, "winerror", None) not in (5, 32, 145):
                raise OSError(f"QA cleanup failed at {directory}: {err}") from err
            time.sleep(delay)


@contextmanager
def scratch():
    directory = Path(tempfile.mkdtemp(prefix="qa-"))
    live = {}
    try:
        yield directory, live
    finally:
        # The pool has joined. Reap every unsubmitted, active or spare worker
        # even if submission failed partway or another stop failed. If exit
        # cannot be confirmed, retain the directory rather than delete in use.
        original = sys.exception()
        try:
            with ExitStack() as stack:
                for process, pending in live.items():
                    if pending is not None:
                        stack.callback(wait_redirect, pending, process.pid, LAUNCHER_EXIT_TIMEOUT)
                    stack.callback(stop, process, pending is None)
        except (OSError, subprocess.TimeoutExpired) as err:
            raise OSError(f"{original}. {err}. QA files retained at {directory}") from err
        try:
            cleanup(directory)
        except OSError as err:
            if original:
                raise OSError(f"{original}. {err}") from err
            raise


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


def execute(worker, attempt, check, bundle, timeout):
    process, directory = worker
    work = attempt.work
    job = dict(bundle, ticket=uuid.uuid4().hex, check=check, cases=work["suites"][check]["cases"])
    try:
        if attempt.manifest:
            job["external"] = inputs.stage(attempt, check, directory)
        # A long write to a Windows stdin pipe can outlive communicate's timeout.
        # Pass only the digest through the pipe after staging the request.
        request = encode(job).encode()
        (directory / ".qa-request").write_bytes(request)
        with attempt.hold("stage"):
            process.stdin.write(digest(request).encode())
            process.stdin.close()
        deadline = time.monotonic() + timeout
        process.wait(timeout=timeout)
        require(time.monotonic() <= deadline, "Worker timed out")
        require(process.returncode == 0, f"Worker exited with code {process.returncode}")
        with (directory / ".qa-response").open("rb") as output:
            raw = output.read(2 * MIB + 1)
        require(len(raw) <= 2 * MIB, "Oversized worker response")
        status, proof = receipt(work, check, job, process.pid, raw)
        return dict(id=check, status=status, automated=True, sha256=digest(proof)), proof
    except subprocess.TimeoutExpired:
        return dict(id=check, status="BLOCKED", observation="Worker timed out"), None
    except inputs.Revoked:
        raise
    except (OSError, ValueError, RecursionError) as err:
        return dict(id=check, status="BLOCKED", observation=str(err)[:800]), None
    finally:
        stop(process)


def dispatch(attempt, directory, live, sha, workers, reserve, timeout):
    ws, work = attempt.ws, attempt.work
    bundle = dict(snapshot=str(directory), files=work["files"])
    checks = list(work["suites"])
    ready = []
    results = []

    def prepare(count, *, optional=False):
        for _ in range(count):
            cwd = directory / uuid.uuid4().hex
            try:
                process = start(cwd, sha)
            except OSError as err:
                if optional:
                    return 0  # Retry only on demand after this wave frees resources.
                raise OSError(f"Cannot start QA worker {worker_executable()}: {err}") from err
            live[process] = cwd
            confirm_worker(process, cwd)
            live[process] = None
            ready.append((process, cwd))
        return count

    with ThreadPoolExecutor(workers) as pool:
        prepare(min(len(checks), workers))
        if attempt.manifest:
            with assignment.hold_current(ws, work, None, "stage"):
                attempt.manifest.verify()
        require(all(p.poll() is None for p, _ in ready), "QA worker exited before claim")
        assignment.claim(ws, work, attempt.ticket)
        while checks:
            batch, checks = checks[:workers], checks[workers:]
            prepare(len(batch) - len(ready))
            require(
                assignment.snapshot(ws, work["run"], work["task"]) == work,
                "QA assignment changed",
            )
            active, ready = ready, []
            futures = [
                pool.submit(execute, worker, attempt, check, bundle, timeout)
                for worker, check in zip(active, batch, strict=True)
            ]
            # Only empty workers may overlap this batch. Never reuse an interpreter.
            reserve = prepare(min(len(checks), reserve), optional=True)
            results.extend(f.result() for f in futures)
            for process, cwd in active:
                del live[process]
                cleanup(cwd)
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
        and type(timeout) in (float, int)
        and 0 < timeout <= 3600
        and math.isfinite(timeout),
        "Invalid worker, reserve or timeout limit",
    )
    work = assignment.snapshot(ws, run, task)
    require(assigned and work["assignment"] == assigned and work["suites"], "Wrong QA assignment")
    destination(ws, run, evidence)
    authorization = inputs.authorize(ws, work, sha, external, external_sha256)
    ticket = fingerprint([sha, external_sha256, uuid.uuid4().hex])
    attempt = inputs.Attempt(ws, work, ticket, authorization)
    with scratch() as (directory, live):
        capture(ws, work, Path(adapter), sha, directory)
        results = dispatch(attempt, directory, live, sha, workers, reserve, timeout)
    require(assignment.snapshot(ws, run, task) == work, "QA assignment changed")
    folder = destination(ws, run, evidence)
    reports = []
    for report, proof in results:
        if proof is not None:
            path = folder / (uuid.uuid4().hex + ".json")
            with attempt.hold("pin"):
                with path.open("xb") as stream:
                    stream.write(proof)
                name = path.relative_to(ws.root).as_posix()
                require(ws.hash_file(name) == report["sha256"], "Evidence changed")
            report["files"] = [name]
        reports.append(report)
    if authorization:
        with attempt.hold("pin"):
            pass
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
    # Detached pythonw may have neither stream. Reject an undeliverable CLI
    # request before opening the ledger. The in-process API returns its result.
    try:
        for channel in (sys.stderr, sys.stdout):
            output = getattr(channel, "buffer", None)
            if output is None or output.closed or not output.writable():
                if channel is sys.stdout and sys.stderr is not None:
                    sys.stderr.buffer.write(b'{"error":"QA CLI requires writable stdout"}\n')
                return 2
    except (OSError, ValueError):
        return 2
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
