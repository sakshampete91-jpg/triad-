export type ExecutionState =
  | 'IDLE'
  | 'VALIDATING_INPUT'
  | 'PLANNING'
  | 'EXECUTING'
  | 'VALIDATING'
  | 'REVIEWING'
  | 'REVISION_REQUIRED'
  | 'REWORKING'
  | 'APPROVED'
  | 'NEEDS_ATTENTION'
  | 'FAILED'
  | 'CANCELLED';

export type AgentName = 'mastermind' | 'workhorse' | 'devils_advocate';

export type AgentCardStatus = 'idle' | 'running' | 'completed' | 'revising' | 'failed';

export interface EventBriefInput {
  event_type: string;
  event_date: string;
  total_budget_inr: number;
  guest_count: number;
  duration_hours: number;
  start_time: string;
  timezone: string;
  venue_context?: string | null;
}

export interface MastermindTask {
  task_id: string;
  title: string;
  owner_role: string;
  depends_on: string[];
  resources: string[];
  stage: 'before_event' | 'event_day' | 'after_event';
}

export interface ResponsibilityAssignment {
  role: string;
  responsibilities: string[];
}

export interface MastermindPlan {
  planning_objectives: string[];
  task_breakdown: MastermindTask[];
  responsibility_assignments: ResponsibilityAssignment[];
  dependencies: string[];
  required_resources: string[];
  constraints: string[];
  initial_risk_considerations: string[];
}

export interface ScheduleItem {
  item_id: string;
  activity: string;
  start_time: string;
  end_time: string;
  start_iso: string;
  end_iso: string;
  duration_minutes: number;
  assigned_role: string;
  dependencies: string[];
  resources: string[];
  kind: 'setup' | 'core' | 'buffer' | 'cleanup';
}

export interface BudgetCategoryAllocation {
  category: string;
  allocation_weight: number;
  amount_paise: number;
  amount_inr: number;
  percentage: number;
  reason: string;
  essential: boolean;
  is_contingency: boolean;
}

export interface BudgetSummary {
  total_budget_paise: number;
  total_allocated_paise: number;
  remaining_paise: number;
  contingency_paise: number;
  cost_per_guest_paise: number;
  total_budget_inr: number;
  total_allocated_inr: number;
  remaining_inr: number;
  contingency_inr: number;
  cost_per_guest_inr: number;
  categories: BudgetCategoryAllocation[];
}

export interface ChecklistItem {
  task_id: string;
  task: string;
  description: string;
  priority: 'high' | 'medium' | 'low';
  assigned_role: string;
  due_date: string;
  stage: 'before_event' | 'event_day' | 'after_event';
  dependencies: string[];
  completed: boolean;
}

export interface ValidationIssue {
  code: string;
  severity: 'critical' | 'warning';
  area: 'schedule' | 'budget' | 'checklist';
  affected_item: string;
  message: string;
}

export interface ValidationReport {
  passed: boolean;
  critical_count: number;
  warning_count: number;
  issues: ValidationIssue[];
}

export interface ReviewIssue {
  issue_id: string;
  area: 'schedule' | 'budget' | 'checklist' | 'operations';
  severity: 'critical' | 'high' | 'medium' | 'low';
  affected_item: string;
  evidence: string;
  recommended_correction: string;
}

export interface DevilsAdvocateReview {
  review_status: 'approved' | 'revision_required';
  issues: ReviewIssue[];
  correction_instructions: string[];
  final_recommendation: string;
}

export interface AgentTraceEntry {
  agent: 'mastermind' | 'workhorse' | 'devils_advocate' | 'deterministic_validator';
  cycle: number;
  status: 'started' | 'completed' | 'failed';
  summary: string;
  duration_ms: number | null;
}

export interface EventPlanResponse {
  run_id: string;
  state: ExecutionState;
  revision_count: number;
  brief: EventBriefInput;
  mastermind: MastermindPlan;
  schedule: ScheduleItem[];
  budget: BudgetSummary;
  checklist: ChecklistItem[];
  validation: ValidationReport;
  review: DevilsAdvocateReview;
  agent_traces: AgentTraceEntry[];
  privacy_notice: string;
}

export type StreamEventType =
  | 'run.started'
  | 'agent.started'
  | 'agent.completed'
  | 'validation.completed'
  | 'review.completed'
  | 'revision.started'
  | 'plan.completed'
  | 'run.failed';

export interface StreamEventPayload {
  event: StreamEventType;
  run_id: string;
  state: ExecutionState;
  cycle: number;
  agent: AgentName | null;
  summary: string;
  data: EventPlanResponse | null;
}

export interface AgentStatusState {
  mastermind: { status: AgentCardStatus; summary: string };
  workhorse: { status: AgentCardStatus; summary: string };
  devils_advocate: { status: AgentCardStatus; summary: string };
}
