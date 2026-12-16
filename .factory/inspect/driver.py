"""Inspector driver: every check on a base tree and a head tree, one JSON document out.

Used three ways:
- by hand or in the self-tests: two folders, nothing from GitHub needed;
- by check.yml (no write token): it also runs the check command at base and head and a hidden check;
- by verdict.yml (trusted, from the default branch): it never runs code from the change; it takes the
  run results from check.yml's artifact as data and re-does every static check itself.
"""

import argparse
import json
import os
import re
import subprocess
import sys

import assertions
import fresh
import paths
import risk
import runner
import secretscan
import summary
import testnames
from common import (
    DEFAULT_POLICY, GREEN, INSPECTOR_VERSION, POLICY_PATH, RED, RULE_VERSIONS, SKIPPED,
    body_marker, changed_files, load_policy, policy_runner, read_tree, result,
)

HEX40 = re.compile(r"^[0-9a-f]{40}$")
TASK = re.compile(r"^T[0-9]{1,3}$")


def _git_head(folder):
    try:
        out = subprocess.run(["git", "-C", folder, "rev-parse", "HEAD"], capture_output=True, text=True, timeout=30)
    except OSError:
        return None
    sha = out.stdout.strip()
    return sha if out.returncode == 0 and HEX40.match(sha) else None


def clean_run(data):
    """A run result read from an artifact is data from an untrusted job: keep known fields of known types."""
    if not isinstance(data, dict):
        return None
    names = data.get("names") if isinstance(data.get("names"), dict) else {}
    names = {str(k)[:300]: str(v)[:40] for k, v in list(names.items())[:5000]}
    out_hash = data.get("out_hash")
    return {
        "exit": data["exit"] if isinstance(data.get("exit"), int) and not isinstance(data.get("exit"), bool) else 999,
        "timed_out": data.get("timed_out") is True,
        "seconds": data.get("seconds") if isinstance(data.get("seconds"), (int, float)) else None,
        "out_hash": out_hash if isinstance(out_hash, str) and re.fullmatch(r"[0-9a-f]{64}", out_hash) else None,
        "ran": data["ran"] if isinstance(data.get("ran"), int) and not isinstance(data.get("ran"), bool) else None,
        "names": names,
        "tail": [str(t)[:400] for t in data.get("tail", [])[:30]] if isinstance(data.get("tail"), list) else [],
        "task": str(data.get("task"))[:10] if data.get("task") is not None else None,
    }


def inspect(base_dir, head_dir, policy_file=None, mode="test", body=None, head_sha=None, base_sha=None,
            merge_sha=None, run="both", run_results=None, hidden_root=None, timeout=600):
    """Run every check; return the report (a dict). mode is pr, test or main."""
    report = {
        "inspector_version": INSPECTOR_VERSION,
        "rule_versions": dict(RULE_VERSIONS),
        "mode": mode,
        "head_sha": head_sha,
        "base_sha": base_sha,
        "merge_sha": merge_sha,
        "results": [],
        "runs": {},
        "hidden": None,
    }
    results = report["results"]
    policy_file = policy_file or os.path.join(base_dir, POLICY_PATH)
    policy, error = load_policy(policy_file)
    results.append(result("policy", RED, error) if error else result("policy", GREEN, "read from the base commit"))
    effective = policy or DEFAULT_POLICY
    kind = policy_runner(policy)     # "unittest" unless the policy at base says "pytest" (P01)

    if mode == "main":
        if policy and run != "none":
            report["runs"]["head"] = runner.run_check(policy["check_command"], head_dir, timeout, kind)
        elif run_results:
            head = clean_run((run_results.get("runs") or {}).get("head"))
            if head:
                report["runs"]["head"] = head
        results.append(_check_command(report["runs"].get("head"), policy, kind))
        return _finish(report)

    base_tree = read_tree(base_dir)
    head_tree = read_tree(head_dir)
    changed = changed_files(base_tree, head_tree)
    report["changed_files"] = changed
    results.append(paths.check_protected(changed, effective, kind))
    results.append(paths.check_size(changed, effective))
    results.append(paths.check_shadowing(changed, head_tree))
    base_scan = testnames.scan_tree(base_tree, kind)
    head_scan = testnames.scan_tree(head_tree, kind)
    results.append(testnames.check_names(base_scan, head_scan))
    results.append(testnames.check_skips(base_scan, head_scan))
    results.append(assertions.check_assertions(base_scan, head_scan))
    results.append(secretscan.check_secrets(changed, base_tree, head_tree, effective))
    risk_result = risk.check_risk(changed, effective, body, mode)
    report["risk_floor"] = risk_result.get("floor")
    results.append(risk_result)
    results.append(fresh.check_fresh(body, head_sha, mode))

    task = body_marker(body, "Hidden-Check") if mode == "pr" else None
    if run_results is not None:
        runs = run_results.get("runs") if isinstance(run_results.get("runs"), dict) else {}
        for label in ("base", "head"):
            cleaned = clean_run(runs.get(label))
            if cleaned:
                report["runs"][label] = cleaned
        hidden = clean_run(run_results.get("hidden"))
        report["hidden"] = hidden
    else:
        if policy and run in ("head", "both"):
            report["runs"]["head"] = runner.run_check(policy["check_command"], head_dir, timeout, kind)
        if policy and run == "both":
            report["runs"]["base"] = runner.run_check(policy["check_command"], base_dir, timeout, kind)
        if task and TASK.match(task) and run != "none":
            report["hidden"] = runner.run_hidden(task, hidden_root or os.path.join(base_dir, "factory", "hidden"), head_dir, timeout, kind)
    results.append(_check_command(report["runs"].get("head"), policy, kind))
    results.append(testnames.check_runs(report["runs"].get("base"), report["runs"].get("head")))
    results.append(_hidden(task, report["hidden"], kind))
    return _finish(report)


def _check_command(run, policy, kind="unittest"):
    if not policy:
        return result("check_command", RED, "not run: no valid policy at base")
    if not run:
        return result("check_command", RED, "no result for the check command `%s`" % policy["check_command"])
    if run.get("timed_out"):
        return result("check_command", RED, "`%s` stopped at the time limit" % policy["check_command"])
    unreadable = kind == "pytest" and not testnames.readable_pytest(run)
    if run.get("exit") != 0:
        if unreadable:      # exit 5 (nothing collected), 127 (no pytest), an import or collection error: say what is missing
            return result("check_command", RED, "no readable pytest result: `%s` exited %s" % (policy["check_command"], run.get("exit")))
        return result("check_command", RED, "`%s` exited %s" % (policy["check_command"], run.get("exit")))
    if unreadable:          # exit 0 but no test names, no summary line, or names and count that disagree
        return result("check_command", RED, "no readable pytest result: `%s` exited 0 but the output has %d test names and %s counted "
                      "(the check command must print one line per test: pytest -v, and -vv or -o addopts= when the repository's config has -q)" % (policy["check_command"], len(run.get("names") or {}), run.get("ran")))
    if kind != "pytest" and run.get("ran") is None:
        # a unittest run always prints "Ran N tests"; without it the output is not unittest's (the policy may name
        # the wrong runner: a pytest repository under "unittest" used to pass here as "passed, None tests ran")
        return result("check_command", RED, "no readable unittest result: `%s` exited 0 but printed no `Ran N tests` line "
                      "(does the policy's runner setting match the check command?)" % policy["check_command"])
    return result("check_command", GREEN, "`%s` passed, %s tests ran" % (policy["check_command"], run.get("ran")))


def _hidden(task, hidden, kind="unittest"):
    if not task:
        return result("hidden_check", SKIPPED, "no Hidden-Check line in the PR body")
    if not TASK.match(task):
        return result("hidden_check", RED, "Hidden-Check value %r is not T<number>" % task[:20])
    if not hidden:
        return result("hidden_check", RED, "hidden check %s has no result" % task)
    if hidden.get("task") != task:
        return result("hidden_check", RED, "hidden check result is for %s, the body names %s" % (hidden.get("task"), task))
    if hidden.get("exit") != 0:
        return result("hidden_check", RED, "hidden check %s failed (exit %s)" % (task, hidden.get("exit")))
    if kind == "pytest" and not testnames.readable_pytest(hidden):
        return result("hidden_check", RED, "hidden check %s: no readable pytest result" % task)
    return result("hidden_check", GREEN, "hidden check %s passed (%s tests)" % (task, hidden.get("ran")))


def _finish(report):
    report["overall"] = RED if any(r["result"] == RED for r in report["results"]) else GREEN
    head = report["runs"].get("head") or {}
    report["out_hash"] = head.get("out_hash")
    report["status_description"] = "sha=%s out=%s" % ((report.get("head_sha") or "unknown")[:12], (report["out_hash"] or "none")[:12])
    return report


def public(report):
    """The report without full outputs (they go in their own files)."""
    out = dict(report)
    out["runs"] = {k: {kk: vv for kk, vv in v.items() if kk != "output"} for k, v in report["runs"].items()}
    if report.get("hidden"):
        out["hidden"] = {k: v for k, v in report["hidden"].items() if k != "output"}
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="inspect.py",
        description="Factory inspector: compare a base folder and a head folder and print one JSON verdict. Exit 1 if any check is red.",
    )
    parser.add_argument("--base-dir", required=True, help="folder holding the base commit (the policy is read here)")
    parser.add_argument("--head-dir", required=True, help="folder holding the head or merge commit")
    parser.add_argument("--pr-body", help="file holding the PR body; gives pr mode (fresh, Risk and Hidden-Check checks)")
    parser.add_argument("--mode", choices=["pr", "test", "main"], help="default: pr with --pr-body, else test")
    parser.add_argument("--policy", help="policy file (default: <base-dir>/%s)" % POLICY_PATH)
    parser.add_argument("--head-sha", help="PR head commit (default: git HEAD of --head-dir)")
    parser.add_argument("--base-sha", help="base commit (default: git HEAD of --base-dir)")
    parser.add_argument("--merge-sha", help="merge commit the check ran on, if any")
    parser.add_argument("--run", choices=["both", "head", "none"], default="both", help="run the check command at base and head (default), head only, or not at all")
    parser.add_argument("--run-results", help="take run results from this JSON file instead of running (verdict)")
    parser.add_argument("--hidden-root", help="folder of hidden checks (default: <base-dir>/factory/hidden)")
    parser.add_argument("--timeout", type=int, default=600, help="seconds for each run (default 600)")
    parser.add_argument("--out", help="also write the JSON here")
    parser.add_argument("--summary", help="append the Markdown summary to this file")
    parser.add_argument("--output-dir", help="write the full check outputs here")
    args = parser.parse_args(argv)

    body = None
    if args.pr_body:
        with open(args.pr_body, encoding="utf-8", errors="replace") as fh:
            body = fh.read()
    mode = args.mode or ("pr" if args.pr_body else "test")
    run_results = None
    if args.run_results:
        with open(args.run_results, encoding="utf-8") as fh:
            run_results = json.load(fh)
    report = inspect(
        args.base_dir, args.head_dir, policy_file=args.policy, mode=mode, body=body,
        head_sha=(args.head_sha or _git_head(args.head_dir) or "").lower() or None,
        base_sha=(args.base_sha or _git_head(args.base_dir) or "").lower() or None,
        merge_sha=args.merge_sha, run=args.run, run_results=run_results,
        hidden_root=args.hidden_root, timeout=args.timeout,
    )
    if args.output_dir:
        os.makedirs(args.output_dir, exist_ok=True)
        for label, run in list(report["runs"].items()) + ([("hidden", report["hidden"])] if report.get("hidden") else []):
            if "output" in run:
                with open(os.path.join(args.output_dir, "output-%s.txt" % label), "w", encoding="utf-8") as fh:
                    fh.write(run["output"])
    text = json.dumps(public(report), indent=2, sort_keys=True)
    print(text)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
    if args.summary:
        with open(args.summary, "a", encoding="utf-8") as fh:
            fh.write(summary.render(report))
    return 1 if report["overall"] == RED else 0


if __name__ == "__main__":
    sys.exit(main())
