"""The Markdown summary written to the Actions job summary."""

ICON = {"green": "PASS", "red": "FAIL", "skipped": "skip"}


def render(report):
    lines = [
        "## factory/inspect: %s" % ("RED" if report["overall"] == "red" else "GREEN"),
        "",
        "| Field | Value |",
        "| --- | --- |",
        "| Mode | %s |" % report["mode"],
        "| Head SHA | `%s` |" % (report.get("head_sha") or "unknown"),
        "| Base SHA | `%s` |" % (report.get("base_sha") or "unknown"),
        "| Merge SHA (tree that ran) | `%s` |" % (report.get("merge_sha") or "n/a"),
        "| Output hash (sha256, timings removed) | `%s` |" % (report.get("out_hash") or "none"),
        "| Status description | `%s` |" % report["status_description"],
        "| Risk floor | %s |" % (report.get("risk_floor") or "n/a"),
        "| Inspector | %s, rules %s |" % (report["inspector_version"], ", ".join("%s=%s" % kv for kv in sorted(report["rule_versions"].items()))),
        "",
        "| Check | Result | Detail |",
        "| --- | --- | --- |",
    ]
    for item in report["results"]:
        detail = str(item["detail"]).replace("|", "\\|").replace("\n", " ")
        lines.append("| %s | %s | %s |" % (item["name"], ICON.get(item["result"], item["result"]), detail))
    for label, run in sorted((report.get("runs") or {}).items()):
        tail = run.get("tail") or []
        lines += ["", "<details><summary>check output at %s (last lines)</summary>" % label, "", "```"] + [str(t) for t in tail] + ["```", "</details>"]
    lines.append("")
    return "\n".join(lines)
