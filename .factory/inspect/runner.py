"""Run the check command and a hidden check, and hash the output."""

import hashlib
import os
import re
import shlex
import subprocess
import sys
import time

from testnames import parse_run

_TIMING = [
    (re.compile(r"^(Ran \d+ tests?) in [0-9.]+s$", re.M), r"\1"),
    (re.compile(r"\b\d+(?:\.\d+)?\s?(?:ms|s)\b"), "<time>"),
]


def output_hash(output):
    """sha256 of the output with timings taken out, so the same result gives the same hash."""
    for pattern, repl in _TIMING:
        output = pattern.sub(repl, output)
    return hashlib.sha256(output.encode("utf-8", "replace")).hexdigest()


def _clean_env(extra=None):
    env = {k: v for k, v in os.environ.items() if not re.search(r"TOKEN|SECRET|KEY|PASSWORD|ACTIONS_", k, re.I)}
    env.pop("PYTHONPATH", None)
    env["PYTHONDONTWRITEBYTECODE"] = "1"  # a run must not change the trees it is compared on
    env.update(extra or {})
    return env


def run(argv, cwd, timeout, env_extra=None):
    started = time.monotonic()
    try:
        proc = subprocess.run(
            argv, cwd=cwd, env=_clean_env(env_extra), stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout,
        )
        output, code, timed_out = proc.stdout.decode("utf-8", "replace"), proc.returncode, False
    except subprocess.TimeoutExpired as exc:
        output = (exc.stdout or b"").decode("utf-8", "replace") + "\n[stopped after %ds]\n" % timeout
        code, timed_out = 124, True
    except OSError as exc:
        output, code, timed_out = "cannot start %s: %s\n" % (argv[0], exc), 127, False
    names, ran = parse_run(output)
    return {
        "exit": code,
        "timed_out": timed_out,
        "seconds": round(time.monotonic() - started, 2),
        "out_hash": output_hash(output),
        "ran": ran,
        "names": names,
        "tail": output.splitlines()[-15:],
        "output": output,
    }


def run_check(command, cwd, timeout=600):
    return run(shlex.split(command), cwd, timeout)


def run_hidden(task, hidden_root, head_dir, timeout=600):
    folder = os.path.join(hidden_root, task)
    if not os.path.isdir(folder):
        return {"task": task, "exit": 2, "tail": ["no hidden check folder %s at base" % task], "out_hash": None}
    argv = [sys.executable, "-B", "-P", "-m", "unittest", "discover", "-s", folder, "-t", folder, "-v"]
    got = run(argv, head_dir, timeout, {"PYTHONPATH": os.path.join(os.path.abspath(head_dir), "src")})
    got["task"] = task
    return got
