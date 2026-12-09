import { useCallback, useRef, useState } from 'react';
import { streamEventPlan } from '../services/planningApi';
import type {
  AgentCardStatus,
  AgentStatusState,
  ChecklistItem,
  EventBriefInput,
  EventPlanResponse,
  ExecutionState,
  StreamEventPayload,
} from '../types/planning';

const INITIAL_AGENT_STATUS: AgentStatusState = {
  mastermind: { status: 'idle', summary: 'Awaiting event brief.' },
  workhorse: { status: 'idle', summary: 'Awaiting Mastermind breakdown.' },
  devils_advocate: { status: 'idle', summary: 'Awaiting draft for quality audit.' },
};

function settleActiveAgents(
  prev: AgentStatusState,
  nextStatus: AgentCardStatus,
  summary: string
): AgentStatusState {
  const settle = (entry: { status: AgentCardStatus; summary: string }) =>
    entry.status === 'running' || entry.status === 'revising'
      ? { status: nextStatus, summary }
      : entry;

  return {
    mastermind: settle(prev.mastermind),
    workhorse: settle(prev.workhorse),
    devils_advocate: settle(prev.devils_advocate),
  };
}

export function useEventPlanner() {
  const [executionState, setExecutionState] = useState<ExecutionState>('IDLE');
  const [agentStatus, setAgentStatus] = useState<AgentStatusState>(INITIAL_AGENT_STATUS);
  const [revisionCycle, setRevisionCycle] = useState<number>(0);
  const [statusFeed, setStatusFeed] = useState<string[]>([]);
  const [plan, setPlan] = useState<EventPlanResponse | null>(null);
  const [checklist, setChecklist] = useState<ChecklistItem[]>([]);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [isRunning, setIsRunning] = useState<boolean>(false);

  const abortRef = useRef<AbortController | null>(null);

  const handleEvent = useCallback((payload: StreamEventPayload) => {
    setExecutionState(payload.state);
    setRevisionCycle(payload.cycle);
    setStatusFeed((prev) => [...prev.slice(-11), payload.summary]);

    if (payload.agent) {
      const targetAgent = payload.agent;
      if (payload.event === 'agent.started') {
        setAgentStatus((prev) => ({
          ...prev,
          [targetAgent]: { status: 'running', summary: payload.summary },
        }));
      } else if (payload.event === 'agent.completed' || payload.event === 'review.completed') {
        setAgentStatus((prev) => ({
          ...prev,
          [targetAgent]: { status: 'completed', summary: payload.summary },
        }));
      } else if (payload.event === 'revision.started') {
        setAgentStatus((prev) => ({
          ...prev,
          workhorse: { status: 'revising', summary: payload.summary },
        }));
      }
    }

    if (payload.event === 'plan.completed' && payload.data) {
      setPlan(payload.data);
      setChecklist(payload.data.checklist);
      setIsRunning(false);
    }

    if (payload.event === 'run.failed') {
      setAgentStatus((prev) => settleActiveAgents(prev, 'failed', payload.summary));
      setErrorMessage(payload.summary);
      setIsRunning(false);
    }
  }, []);

  const submitBrief = useCallback(
    async (brief: EventBriefInput) => {
      if (abortRef.current) {
        abortRef.current.abort();
      }
      const controller = new AbortController();
      abortRef.current = controller;

      setIsRunning(true);
      setErrorMessage(null);
      setPlan(null);
      setChecklist([]);
      setRevisionCycle(0);
      setStatusFeed(['Submitting event brief to TRIAD orchestrator...']);
      setExecutionState('VALIDATING_INPUT');
      setAgentStatus(INITIAL_AGENT_STATUS);

      try {
        await streamEventPlan(brief, handleEvent, controller.signal);
      } catch (err) {
        if (controller.signal.aborted) {
          setExecutionState('CANCELLED');
          setAgentStatus((prev) => settleActiveAgents(prev, 'idle', 'Cancelled by user.'));
          setStatusFeed((prev) => [...prev, 'Planning cancelled by user.']);
        } else {
          const message = err instanceof Error ? err.message : 'Unable to complete event plan.';
          setExecutionState('FAILED');
          setAgentStatus((prev) => settleActiveAgents(prev, 'failed', message));
          setErrorMessage(message);
        }
      } finally {
        if (abortRef.current === controller) {
          abortRef.current = null;
        }
        setIsRunning(false);
      }
    },
    [handleEvent]
  );

  const cancelRun = useCallback(() => {
    if (abortRef.current) {
      abortRef.current.abort();
    }
  }, []);

  const toggleChecklistTask = useCallback((taskId: string) => {
    setChecklist((prev) =>
      prev.map((item) => (item.task_id === taskId ? { ...item, completed: !item.completed } : item))
    );
  }, []);

  return {
    executionState,
    agentStatus,
    revisionCycle,
    statusFeed,
    plan,
    checklist,
    errorMessage,
    isRunning,
    submitBrief,
    cancelRun,
    toggleChecklistTask,
  };
}
