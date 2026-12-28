"""Optional in-memory checks for a chat host. No transcripts, files, tools or dispatch."""

from dataclasses import dataclass, replace

from contract import require

OPTIONS = frozenset({"budget", "trial", "handover", "digest", "board", "validation"})


@dataclass(frozen=True)
class Team:
    """Capacity and preferences only. Scope, consent, required checks and stops are fixed."""

    staff: int
    active: int
    structure: str = "direct"
    extras: frozenset[str] = frozenset()

    def __post_init__(self):
        require(type(self.staff) is int and self.staff >= 0, "invalid staff count")
        require(type(self.active) is int and 1 <= self.active <= self.total, "invalid active cap")
        require(self.structure in ("direct", "grouped"), "invalid structure")
        require(self.structure == "direct" or self.staff >= 2, "need a lead and a contributor")
        require(type(self.extras) is frozenset and self.extras <= OPTIONS, "invalid option")

    @property
    def total(self):
        return 1 + self.staff

    def missing(self, available):
        needed = set(self.extras)
        if self.staff:
            needed.add("team")
        if self.structure == "grouped":
            needed.add("delegation")
        return needed.difference(available)


def suggest(need, *, prior=None, same_project=False, **changes):
    """Host supplies the type of work and only confirmed preferences. Never infer approval."""
    defaults = {
        "self_check": Team(0, 1),
        "second_reader": Team(1, 1),
        "parallel": Team(2, 2),
        "separate_decisions": Team(4, 2, "grouped"),
    }
    require(need in defaults, "unknown need")
    base = prior if same_project is True and isinstance(prior, Team) else defaults[need]
    return replace(base, **changes)


class LaunchReview:
    """One per live project launch. Keep only the identity of the latest display in memory."""

    def __init__(self, *, project_lead, goal_known=False):
        require(type(project_lead) is bool, "verify the conversation role")
        self._lead = project_lead
        self.changed(goal_known=goal_known is True)

    def changed(self, *, goal_known=None):
        """Call immediately on any correction, changed scope or lost context."""
        if goal_known is not None:
            self._goal = goal_known is True
        self._shown = None
        self._gaps = False
        self._approved = False

    def displayed(self, *, resolved=False, supported=False):
        """Register an actual display. An incomplete proposal cannot receive approval."""
        self.changed()
        if self._lead and self._goal:
            self._gaps = resolved is not True or supported is not True
            if not self._gaps:
                self._shown = object()
        return self._shown

    def reply(self, display, *, explicit_user=False, edits=False):
        if edits:
            self.changed()
        elif display is not None and display is self._shown and explicit_user is True:
            self._approved = True

    def step(self, *, stopped=False):
        if stopped:
            return "stop"
        if not self._lead:
            return "keep_assignment"
        if not self._goal:
            return "ask_goal"
        if self._gaps:
            return "resolve_gaps"
        if self._shown is None:
            return "show_table"
        if not self._approved:
            return "await_approval"
        return "check_permissions"
