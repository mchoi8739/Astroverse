"""Run one foreground experiment at a time in this Astroverse checkout."""
import errno
import os
from pathlib import Path
import subprocess
import sys
import time
from contextlib import contextmanager


ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / "out" / "simulation.lock"


class SlotBusy(Exception):
    pass


@contextmanager
def slot():
    """Use an OS lock so stale files never block the next run."""
    LOCK.parent.mkdir(exist_ok=True)
    with LOCK.open("a+b") as handle:
        try:
            if os.name == "nt":
                import msvcrt
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            if exc.errno in (errno.EACCES, errno.EAGAIN):
                raise SlotBusy from exc
            raise
        yield


def gpu_jobs():
    result = subprocess.run(
        ["nvidia-smi", "--query-compute-apps=pid", "--format=csv,noheader,nounits"],
        capture_output=True, text=True, check=True, timeout=15,
    )
    return [int(line) for line in result.stdout.splitlines() if line.strip()]


def run(command):
    with slot():
        # Check for independent jobs, including those started outside this wrapper.
        for attempt in range(2):
            if attempt:
                time.sleep(1)
            jobs = gpu_jobs()
            if jobs:
                print(f"GPU busy with PID(s) {jobs}. Retry after they finish.", file=sys.stderr)
                return 75
        return subprocess.call(command)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("Usage: python tools/serial_run.py PROGRAM [ARGS ...]")
    try:
        sys.exit(run(sys.argv[1:]))
    except SlotBusy:
        print("Another simulation is running. Retry after it finishes.", file=sys.stderr)
        sys.exit(75)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        sys.exit(f"Could not acquire the simulation slot or run the command. {exc}")
