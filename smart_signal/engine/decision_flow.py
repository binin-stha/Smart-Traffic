"""Rule-based signal decision engine with 4-phase sequence.

The junction cycles strictly through 4 PHASES (north → south → east → west).
Only ONE phase is released at a time to prevent left-turn collisions.

Phase lifecycle:
    GREEN → (decision to change) → YELLOW → RED, while the next phase goes GREEN.

Rules evaluated while GREEN, in priority order:
  1. Starvation guard  — ANY phase waiting > MAX_WAIT forces an immediate yield to it.
  2. Max-hold cap      — a phase green ≥ MAX_HOLD_TIME is forced to yield.
  3. Minimum green     — a phase holds ≥ MIN_GREEN_TIME before counts may switch it.
  4. Empty queue skip  — if the active phase has 0 vehicles waiting, it yields early.
Pedestrian safety overrides any change: never cut off a phase mid-crossing.
"""


from typing import Any, Dict, List

LOW_THRESHOLD   = 5
HIGH_THRESHOLD  = 15
MAX_HOLD_TIME   = 40
MAX_WAIT        = 90
MIN_GREEN_TIME  = 10   # a phase holds at least this long before counts may switch it
YELLOW_TIME     = 3    # seconds of amber between green and red

PHASES = ["north", "south", "east", "west"]
PHASE_LABEL = {
    "north": "NORTH",
    "south": "SOUTH",
    "east":  "EAST",
    "west":  "WEST"
}


def _get_next_phase(current: str) -> str:
    """Returns the next phase in the strict N -> S -> E -> W sequence."""
    idx = PHASES.index(current)
    return PHASES[(idx + 1) % len(PHASES)]


def decide_green(counts: dict, wait_time: dict, current_green: str, green_held_for: int) -> str:
    """
    counts[p]       = vehicle count on phase p
    wait_time[p]    = seconds since p last had green
    current_green   = phase currently green
    green_held_for  = seconds current_green has been green
    returns: phase that should be green next
    """
    # 1. Starvation — ANY phase waiting too long gets forced green
    starved = [p for p in PHASES if wait_time[p] > MAX_WAIT]
    if starved:
        # If multiple are starved, pick the one that has been waiting longest
        return max(starved, key=lambda p: wait_time[p])

    # 2. Max Hold Cap — force rotation
    if green_held_for >= MAX_HOLD_TIME:
        nxt = _get_next_phase(current_green)
        # Skip empty phases (but check at most 3 times to avoid infinite loop)
        for _ in range(3):
            if counts[nxt] > 0:
                return nxt
            nxt = _get_next_phase(nxt)
        # If all others are empty, just return the immediate next phase anyway
        # (this prevents one phase staying green forever if no traffic arrives anywhere)
        return _get_next_phase(current_green)

    # 3. Minimum green — must hold before counting
    if green_held_for < MIN_GREEN_TIME:
        return current_green

    # 4. Empty queue skip — if we have no traffic, but others do, yield!
    if counts[current_green] == 0:
        nxt = _get_next_phase(current_green)
        for _ in range(3):
            if counts[nxt] > 0:
                return nxt
            nxt = _get_next_phase(nxt)
        return current_green  # No one else has traffic, so we might as well hold

    # Default — hold green until max cap or empty
    return current_green


def _which_rule(counts, wait_time, current_green, green_held_for):
    """Mirror decide_green to report WHICH rule fired (for the reasoning chain)."""
    starved = [p for p in PHASES if wait_time[p] > MAX_WAIT]
    if starved:
        winner = max(starved, key=lambda p: wait_time[p])
        return "STARVATION GUARD", f"{PHASE_LABEL[winner]} waited {wait_time[winner]:.0f}s (> {MAX_WAIT}s) — forced green"

    if green_held_for >= MAX_HOLD_TIME:
        nxt = _get_next_phase(current_green)
        for _ in range(3):
            if counts[nxt] > 0:
                return "MAX HOLD (SKIP EMPTY)", f"{PHASE_LABEL[current_green]} reached {MAX_HOLD_TIME}s — rotated to {PHASE_LABEL[nxt]}"
            nxt = _get_next_phase(nxt)
        return "MAX HOLD REACHED", f"{PHASE_LABEL[current_green]} reached {MAX_HOLD_TIME}s — forced rotation"

    if green_held_for < MIN_GREEN_TIME:
        return "MINIMUM GREEN", f"{PHASE_LABEL[current_green]} within minimum green ({green_held_for:.0f}s < {MIN_GREEN_TIME}s) — hold"

    if counts[current_green] == 0:
        nxt = _get_next_phase(current_green)
        for _ in range(3):
            if counts[nxt] > 0:
                return "EMPTY QUEUE SKIP", f"{PHASE_LABEL[current_green]} is empty — yielding to {PHASE_LABEL[nxt]}"
            nxt = _get_next_phase(nxt)
        return "EMPTY QUEUE HOLD", f"{PHASE_LABEL[current_green]} is empty, but no other traffic exists — hold"

    return "ACTIVE FLOW", f"{PHASE_LABEL[current_green]} has {counts[current_green]} vehicles flowing — hold green"


class DecisionFlow:
    """Drives the junction: picks a phase, then sequences green → yellow → red."""

    def __init__(self):
        self.current_phase = None
        self.light_phase = "green"          # "green" | "yellow"
        self.pending_phase = None           # phase waiting to go green during yellow
        self.yellow_timer = 0.0
        self.green_held_for = 0.0
        self.phase_wait = {p: 0.0 for p in PHASES}
        self.decision_log: List[Dict[str, Any]] = []
        self.total_elapsed = 0.0
        self.last_rule = ""
        self.last_reason = ""

    # ── signal mapping + safety invariant ─────────────────────────────────
    def _signal_state(self) -> Dict[str, str]:
        state = {}
        for p in PHASES:
            if p == self.current_phase:
                state[p] = "yellow" if self.light_phase == "yellow" else "green"
            else:
                state[p] = "red"
        return self._enforce_conflict_lock(state)

    def _enforce_conflict_lock(self, state: Dict[str, str]) -> Dict[str, str]:
        """At most one phase may show a releasing colour (green or yellow)."""
        releasing = [p for p, col in state.items() if col in ("green", "yellow")]
        if len(releasing) > 1:
            for p in PHASES:
                if p != self.current_phase:
                    state[p] = "red"
        return state

    # ── phase transitions ─────────────────────────────────────────────────
    def _begin_yellow(self, nxt, rule, reason):
        self.light_phase = "yellow"
        self.pending_phase = nxt
        self.yellow_timer = 0.0
        self.last_rule, self.last_reason = rule, reason
        self.decision_log.append({
            "time": round(self.total_elapsed, 1),
            "from": self.current_phase, "to": nxt, "rule": rule, "reason": reason,
        })
        self.decision_log = self.decision_log[-40:]

    def _complete_transition(self):
        self.current_phase = self.pending_phase
        self.light_phase = "green"
        self.pending_phase = None
        self.yellow_timer = 0.0
        self.green_held_for = 0.0
        self.phase_wait[self.current_phase] = 0.0

    # ── the rules (only run while green) ──────────────────────────────────
    def _decide(self, phase_counts, crossing_phases):
        if self.current_phase is None:
            nxt = decide_green(phase_counts, self.phase_wait, "north", 0)
            self.current_phase = nxt
            self.green_held_for = 0.0
            self.phase_wait[nxt] = 0.0
            self.last_rule, self.last_reason = "INITIAL PHASE", f"opening with {PHASE_LABEL[nxt]}"
            self.decision_log.append({
                "time": round(self.total_elapsed, 1), "from": None, "to": nxt,
                "rule": "INITIAL PHASE", "reason": f"opening with {PHASE_LABEL[nxt]}",
            })
            return

        nxt = decide_green(phase_counts, self.phase_wait, self.current_phase, self.green_held_for)
        rule, reason = _which_rule(phase_counts, self.phase_wait, self.current_phase, self.green_held_for)
        forced = False

        # 1. starvation overrides everything
        if any(w > MAX_WAIT for w in self.phase_wait.values()) and nxt != self.current_phase:
            forced = True

        # 2. max-hold cap — force a yield when open too long
        if self.green_held_for >= MAX_HOLD_TIME and nxt != self.current_phase:
            forced = True

        # 3. pedestrian safety — never cut off a crossing mid-walk
        if self.current_phase in crossing_phases and nxt != self.current_phase:
            nxt = self.current_phase
            rule, reason = "PEDESTRIAN HOLD", f"pedestrians crossing on {PHASE_LABEL[self.current_phase]} — hold green"

        if nxt != self.current_phase:
            self._begin_yellow(nxt, rule, reason)   # start amber, switch later
        else:
            self.last_rule, self.last_reason = rule, reason

    # ── main tick ─────────────────────────────────────────────────────────
    def evaluate(self, counts_by_dir, dt, force=False):
        self.total_elapsed += dt

        phase_counts = {
            p: counts_by_dir.get(p, {}).get("vehicle", 0)
            for p in PHASES
        }
        crossing_phases = set()
        for p, c in counts_by_dir.items():
            if c.get("crossing_pedestrians", 0) > 0:
                crossing_phases.add(p)

        # the releasing phase is held at zero wait; the others accumulate
        for p in PHASES:
            if p == self.current_phase:
                self.phase_wait[p] = 0.0
            else:
                self.phase_wait[p] += dt

        if self.light_phase == "yellow":
            # see the amber through — no new decisions mid-transition
            self.yellow_timer += dt
            if self.yellow_timer >= YELLOW_TIME:
                self._complete_transition()
        else:
            self.green_held_for += dt
            self._decide(phase_counts, crossing_phases)

        signal_state = self._signal_state()

        starved = [p for p, w in self.phase_wait.items() if w > MAX_WAIT]
        locked = [p for p in PHASES if p != self.current_phase]

        steps = [
            {"name": "VEHICLE COUNTS", "detail": dict(phase_counts)},
            {"name": "STARVATION", "alert": bool(starved),
             "detail": {p: round(self.phase_wait[p], 1) for p in PHASES}},
            {"name": "PEDESTRIANS", "alert": bool(crossing_phases),
             "detail": sorted(crossing_phases) if crossing_phases else "none crossing"},
            {"name": "PHASE", "alert": self.light_phase == "yellow",
             "detail": (f"{PHASE_LABEL.get(self.current_phase)} YELLOW → {PHASE_LABEL.get(self.pending_phase)}"
                        if self.light_phase == "yellow" else f"{PHASE_LABEL.get(self.current_phase)} GREEN")},
            {"name": "CONFLICT LOCK", "alert": False,
             "detail": f"{PHASE_LABEL.get(self.current_phase)} releasing · 3 directions locked red"},
            {"name": "DECISION", "detail": {"phase": self.current_phase,
                                            "rule": self.last_rule, "reason": self.last_reason}},
            {"name": "SIGNAL STATE", "detail": signal_state},
        ]

        return {
            "steps": steps,
            "signal_state": signal_state,
            "current_phase": self.current_phase,
            "light_phase": self.light_phase,
            "pending_phase": self.pending_phase,
            "phase_lock": {"green_phase": self.current_phase, "locked_phases": locked},
            "green_held_for": self.green_held_for,
            "yellow_timer": self.yellow_timer,
            "hold_remaining": max(0.0, MAX_HOLD_TIME - self.green_held_for),
            "phase_counts": phase_counts,
            "phase_wait": dict(self.phase_wait),
            "last_rule": self.last_rule,
            "last_reason": self.last_reason,
            "decision_log": list(self.decision_log),
        }