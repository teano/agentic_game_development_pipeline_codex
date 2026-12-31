"""Select a direct interpreter for isolated child processes."""

import os
import sys
import time
from pathlib import Path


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


def wait_redirect(directory, launcher_pid, timeout):
    """Wait only. A reported PID never authorizes termination or dispatch."""
    with (directory / "ready").open("rb") as stream:
        raw = stream.read(32)
    if not raw.isdigit() or not 0 < int(raw) < 2**31:
        raise OSError("Unverified QA worker PID")
    pid = int(raw)
    if pid == launcher_pid:
        return
    if os.name == "nt":
        import _winapi

        try:
            handle = _winapi.OpenProcess(_winapi.SYNCHRONIZE, False, pid)
        except OSError as err:
            if err.winerror == 87:  # No process with this PID.
                return
            raise
        try:
            if _winapi.WaitForSingleObject(handle, int(timeout * 1000)) == _winapi.WAIT_OBJECT_0:
                return
        finally:
            _winapi.CloseHandle(handle)
    else:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            try:
                os.kill(pid, 0)  # POSIX existence check, sends no signal.
            except ProcessLookupError:
                return
            time.sleep(0.05)
    raise OSError(f"Cannot confirm exit of redirected QA worker {pid}")
