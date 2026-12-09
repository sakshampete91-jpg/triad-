from app.schemas.planning import ExecutionState

ALLOWED_TRANSITIONS: dict[ExecutionState, frozenset[ExecutionState]] = {
    ExecutionState.IDLE: frozenset({ExecutionState.VALIDATING_INPUT}),
    ExecutionState.VALIDATING_INPUT: frozenset(
        {ExecutionState.PLANNING, ExecutionState.FAILED, ExecutionState.CANCELLED}
    ),
    ExecutionState.PLANNING: frozenset(
        {ExecutionState.EXECUTING, ExecutionState.FAILED, ExecutionState.CANCELLED}
    ),
    ExecutionState.EXECUTING: frozenset(
        {ExecutionState.VALIDATING, ExecutionState.FAILED, ExecutionState.CANCELLED}
    ),
    ExecutionState.VALIDATING: frozenset(
        {ExecutionState.REVIEWING, ExecutionState.FAILED, ExecutionState.CANCELLED}
    ),
    ExecutionState.REVIEWING: frozenset(
        {
            ExecutionState.APPROVED,
            ExecutionState.REVISION_REQUIRED,
            ExecutionState.NEEDS_ATTENTION,
            ExecutionState.FAILED,
            ExecutionState.CANCELLED,
        }
    ),
    ExecutionState.REVISION_REQUIRED: frozenset(
        {ExecutionState.REWORKING, ExecutionState.NEEDS_ATTENTION, ExecutionState.CANCELLED}
    ),
    ExecutionState.REWORKING: frozenset(
        {ExecutionState.VALIDATING, ExecutionState.FAILED, ExecutionState.CANCELLED}
    ),
    ExecutionState.APPROVED: frozenset(),
    ExecutionState.NEEDS_ATTENTION: frozenset(),
    ExecutionState.FAILED: frozenset(),
    ExecutionState.CANCELLED: frozenset(),
}


class InvalidStateTransitionError(RuntimeError):
    """Raised when attempting an illegal execution state transition."""


class OrchestrationStateMachine:
    """Explicit state machine governing TRIAD multi-agent workflow transitions."""

    def __init__(self, initial: ExecutionState = ExecutionState.IDLE) -> None:
        self._state = initial
        self._history: list[ExecutionState] = [initial]

    @property
    def state(self) -> ExecutionState:
        return self._state

    @property
    def history(self) -> tuple[ExecutionState, ...]:
        return tuple(self._history)

    def transition(self, next_state: ExecutionState) -> ExecutionState:
        allowed = ALLOWED_TRANSITIONS[self._state]
        if next_state not in allowed:
            raise InvalidStateTransitionError(
                f"Illegal state transition: {self._state.value} -> {next_state.value}"
            )
        self._state = next_state
        self._history.append(next_state)
        return self._state
