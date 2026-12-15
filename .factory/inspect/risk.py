"""Minimum risk from the paths a change touches (floors come from the base policy)."""

from common import GREEN, RED, RISK_LEVELS, SKIPPED, body_marker, match_any, result


def risk_floor(changed, policy):
    """(floor, [why]): the highest min_risk among the floors whose glob matches a changed path."""
    floor, why = "low", []
    for entry in policy.get("risk_floors", []):
        hits = [p for p in changed if match_any(p, [entry["glob"]])]
        if not hits:
            continue
        level = entry["min_risk"]
        if RISK_LEVELS.index(level) > RISK_LEVELS.index(floor):
            floor, why = level, []
        if level == floor:
            why.append("%s (%s)" % (entry["glob"], hits[0]))
    return floor, why


def check_risk(changed, policy, body, mode):
    floor, why = risk_floor(changed, policy)
    reason = "risk floor %s%s" % (floor, " from " + ", ".join(why) if why else "")
    if mode != "pr":
        return result("risk_floor", SKIPPED, "test mode, no PR body; " + reason, floor=floor)
    stated = (body_marker(body, "Risk") or "").lower()
    if stated not in RISK_LEVELS:
        return result("risk_floor", RED, "PR body has no valid `Risk:` line; " + reason, floor=floor)
    if RISK_LEVELS.index(stated) < RISK_LEVELS.index(floor):
        return result("risk_floor", RED, "Risk: %s is below the %s" % (stated, reason), floor=floor)
    return result("risk_floor", GREEN, "Risk: %s meets the %s" % (stated, reason), floor=floor)
