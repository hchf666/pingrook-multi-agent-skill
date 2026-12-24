"""Advisory checks for a host. No permission changes or automatic model selection."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Trial:
    project: str
    member: str
    specialty: str
    task: str
    reviewer: str
    evidence: str
    real_work: bool = False
    low_risk: bool = False
    accepted: bool = False


def ready_for_review(project, member, specialty, reviewer, trials):
    """May the lead consider one next responsibility in this specialty? Never a grant."""
    if not 1 <= len(trials) <= 2 or member == reviewer:
        return False
    expected = (project, member, specialty, reviewer)
    if not all(isinstance(v, str) and v.strip() for v in expected):
        return False
    tasks = set()
    for item in trials:
        if (item.project, item.member, item.specialty, item.reviewer) != expected:
            return False
        if not all(isinstance(v, str) and v.strip() for v in (item.task, item.evidence)):
            return False
        if item.task in tasks or not all(
            flag is True for flag in (item.real_work, item.low_risk, item.accepted)
        ):
            return False
        tasks.add(item.task)
    return True


@dataclass(frozen=True)
class Evaluation:
    kind: str
    sample: str
    rubric: str
    results: dict[str, bool]


def quality_action(baseline, candidate, critical, *, in_use=False):
    """Compare the same cases with the same bar. A pilot still needs authorization."""
    fallback = "restore_and_recheck" if in_use else "keep_baseline"
    if not isinstance(critical, (set, frozenset)) or not critical:
        return fallback
    for key in ("kind", "sample", "rubric"):
        value = getattr(baseline, key)
        if not isinstance(value, str) or not value.strip() or value != getattr(candidate, key):
            return fallback
    a, b = baseline.results, candidate.results
    if a.keys() != b.keys() or not critical <= a.keys():
        return fallback
    for case, passed in a.items():
        if type(passed) is not bool or type(b[case]) is not bool:
            return fallback
        if case in critical and not (passed and b[case]):
            return fallback
        if passed and not b[case]:
            return fallback
    return "retain_within_scope" if in_use else "eligible_for_pilot"
