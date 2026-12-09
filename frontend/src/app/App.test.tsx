import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, describe, expect, it, vi } from 'vitest';
import type { EventPlanResponse, StreamEventPayload } from '../types/planning';
import { buildPlanJson, buildScheduleCsv, buildScheduleIcs } from '../utils/exporters';
import { App } from './App';

function makeMockPlan(overrides: Partial<EventPlanResponse> = {}): EventPlanResponse {
  return {
    run_id: 'run-test123',
    state: 'APPROVED',
    revision_count: 1,
    brief: {
      event_type: 'Annual Product Summit',
      event_date: '2026-11-20',
      total_budget_inr: 500000,
      guest_count: 150,
      duration_hours: 6,
      start_time: '09:00',
      timezone: 'Asia/Kolkata',
      venue_context: 'Bengaluru Auditorium',
    },
    mastermind: {
      planning_objectives: ['Execute seamless summit within INR 5,00,000 budget.'],
      task_breakdown: [
        {
          task_id: 'T1',
          title: 'Lock venue & AV',
          owner_role: 'Venue Lead',
          depends_on: [],
          resources: ['Hall'],
          stage: 'before_event',
        },
      ],
      responsibility_assignments: [
        { role: 'Venue Lead', responsibilities: ['AV Readiness', 'Stage Setup'] },
      ],
      dependencies: ['AV check precedes doors opening'],
      required_resources: ['Auditorium', 'Microphones'],
      constraints: ['Hard exit at 17:00'],
      initial_risk_considerations: ['Morning registration queue bottleneck'],
    },
    schedule: [
      {
        item_id: 'SCH-1',
        activity: '=Venue & AV Setup',
        start_time: '08:00',
        end_time: '09:00',
        start_iso: '2026-11-20T08:00:00+05:30',
        end_iso: '2026-11-20T09:00:00+05:30',
        duration_minutes: 60,
        assigned_role: 'Venue Lead',
        dependencies: [],
        resources: ['Mics'],
        kind: 'setup',
      },
      {
        item_id: 'SCH-2',
        activity: 'Keynote Session',
        start_time: '09:00',
        end_time: '11:00',
        start_iso: '2026-11-20T09:00:00+05:30',
        end_iso: '2026-11-20T11:00:00+05:30',
        duration_minutes: 120,
        assigned_role: 'Operations Lead',
        dependencies: ['SCH-1'],
        resources: ['Stage'],
        kind: 'core',
      },
    ],
    budget: {
      total_budget_paise: 50000000,
      total_allocated_paise: 50000000,
      remaining_paise: 0,
      contingency_paise: 7500000,
      cost_per_guest_paise: 333333,
      total_budget_inr: 500000,
      total_allocated_inr: 500000,
      remaining_inr: 0,
      contingency_inr: 75000,
      cost_per_guest_inr: 3333.33,
      categories: [
        {
          category: 'Venue & AV',
          allocation_weight: 50,
          amount_paise: 25000000,
          amount_inr: 250000,
          percentage: 50,
          reason: 'Main auditorium and AV crew',
          essential: true,
          is_contingency: false,
        },
        {
          category: 'Contingency Reserve',
          allocation_weight: 50,
          amount_paise: 25000000,
          amount_inr: 250000,
          percentage: 50,
          reason: 'Safety reserve',
          essential: true,
          is_contingency: true,
        },
      ],
    },
    checklist: [
      {
        task_id: 'CHK-1',
        task: 'Sign hall contract',
        description: 'Confirm full-day venue booking.',
        priority: 'high',
        assigned_role: 'Venue Lead',
        due_date: '2026-11-05',
        stage: 'before_event',
        dependencies: [],
        completed: false,
      },
      {
        task_id: 'CHK-2',
        task: 'Test stage mics',
        description: 'Run morning audio check.',
        priority: 'high',
        assigned_role: 'Venue Lead',
        due_date: '2026-11-20',
        stage: 'event_day',
        dependencies: ['CHK-1'],
        completed: false,
      },
      {
        task_id: 'CHK-3',
        task: 'Close vendor invoices',
        description: 'Reconcile receipts.',
        priority: 'medium',
        assigned_role: 'Operations Lead',
        due_date: '2026-11-22',
        stage: 'after_event',
        dependencies: ['CHK-2'],
        completed: false,
      },
    ],
    validation: {
      passed: true,
      critical_count: 0,
      warning_count: 0,
      issues: [],
    },
    review: {
      review_status: 'approved',
      issues: [],
      correction_instructions: [],
      final_recommendation: 'All timings, budget allocations, and checklist stages verified.',
    },
    agent_traces: [
      {
        agent: 'mastermind',
        cycle: 0,
        status: 'completed',
        summary: 'Generated strategy.',
        duration_ms: 420,
      },
    ],
    privacy_notice: 'Event brief processed via backend Gemini API.',
    ...overrides,
  };
}

function makeSseResponse(events: StreamEventPayload[]): Response {
  const encoder = new TextEncoder();
  const payloadText = events
    .map((ev) => `event: ${ev.event}\ndata: ${JSON.stringify(ev)}\n\n`)
    .join('');

  const stream = new ReadableStream<Uint8Array>({
    start(controller) {
      controller.enqueue(encoder.encode(payloadText));
      controller.close();
    },
  });

  return new Response(stream, {
    status: 200,
    headers: { 'Content-Type': 'text/event-stream' },
  });
}

describe('TRIAD Frontend', () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('validates invalid user input including past dates before calling API', async () => {
    const user = userEvent.setup();
    const fetchSpy = vi.spyOn(globalThis, 'fetch');
    render(<App />);

    const eventTypeInput = screen.getByLabelText(/Event Type/i);
    await user.clear(eventTypeInput);
    await user.type(eventTypeInput, 'X');
    const dateInput = screen.getByLabelText(/Event Date/i);
    await user.clear(dateInput);
    await user.type(dateInput, '2020-01-01');
    await user.click(screen.getByRole('button', { name: /Build My Event Plan/i }));

    expect(await screen.findByText(/at least 2 characters/i)).toBeInTheDocument();
    expect(await screen.findByText(/cannot be in the past/i)).toBeInTheDocument();
    expect(fetchSpy).not.toHaveBeenCalled();
  });

  it('settles active agent card from running to failed when run.failed arrives', async () => {
    const user = userEvent.setup();
    const events: StreamEventPayload[] = [
      {
        event: 'agent.started',
        run_id: 'run-fail-1',
        state: 'PLANNING',
        cycle: 0,
        agent: 'mastermind',
        summary: 'Mastermind is breaking down tasks.',
        data: null,
      },
      {
        event: 'run.failed',
        run_id: 'run-fail-1',
        state: 'FAILED',
        cycle: 0,
        agent: null,
        summary: 'Gemini service rejected request.',
        data: null,
      },
    ];

    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(makeSseResponse(events));
    render(<App />);

    await user.click(screen.getByRole('button', { name: /Build My Event Plan/i }));

    expect(await screen.findByText(/Planning Workflow Error/i)).toBeInTheDocument();
    expect(screen.queryByText('Running')).not.toBeInTheDocument();
  });

  it('streams agent progress and renders schedule, budget, interactive checklist, and review', async () => {
    const user = userEvent.setup();
    const plan = makeMockPlan();
    const events: StreamEventPayload[] = [
      {
        event: 'run.started',
        run_id: plan.run_id,
        state: 'VALIDATING_INPUT',
        cycle: 0,
        agent: null,
        summary: 'Validated brief.',
        data: null,
      },
      {
        event: 'agent.completed',
        run_id: plan.run_id,
        state: 'PLANNING',
        cycle: 0,
        agent: 'mastermind',
        summary: 'Mastermind completed strategy.',
        data: null,
      },
      {
        event: 'agent.completed',
        run_id: plan.run_id,
        state: 'EXECUTING',
        cycle: 0,
        agent: 'workhorse',
        summary: 'Workhorse drafted plan.',
        data: null,
      },
      {
        event: 'review.completed',
        run_id: plan.run_id,
        state: 'REVIEWING',
        cycle: 0,
        agent: 'devils_advocate',
        summary: 'Approved after review.',
        data: null,
      },
      {
        event: 'plan.completed',
        run_id: plan.run_id,
        state: 'APPROVED',
        cycle: 1,
        agent: null,
        summary: 'Approved.',
        data: plan,
      },
    ];

    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(makeSseResponse(events));
    render(<App />);

    await user.click(screen.getByRole('button', { name: /Build My Event Plan/i }));

    expect(await screen.findByText(/Reviewed Event Plan/i)).toBeInTheDocument();
    expect(screen.getByText(/Execute seamless summit/i)).toBeInTheDocument();

    // Schedule tab
    await user.click(screen.getByRole('tab', { name: 'Schedule' }));
    expect(screen.getByText(/Keynote Session/i)).toBeInTheDocument();

    // Budget tab
    await user.click(screen.getByRole('tab', { name: 'Budget' }));
    expect(screen.getByText(/Venue & AV/i)).toBeInTheDocument();
    expect(screen.getAllByText(/50\.00%/)).toHaveLength(2);

    // Checklist tab interactive checkbox
    await user.click(screen.getByRole('tab', { name: 'Checklist' }));
    expect(screen.getByText('0 / 3 Completed')).toBeInTheDocument();
    const firstCheckbox = screen.getByRole('checkbox', { name: /Sign hall contract/i });
    await user.click(firstCheckbox);
    expect(screen.getByText('1 / 3 Completed')).toBeInTheDocument();

    // Review tab
    await user.click(screen.getByRole('tab', { name: 'Review' }));
    expect(screen.getByText(/Approved by Devil’s Advocate/i)).toBeInTheDocument();
  });

  it('surfaces stream interruption errors safely', async () => {
    const user = userEvent.setup();
    const encoder = new TextEncoder();
    const incompleteStream = new ReadableStream<Uint8Array>({
      start(controller) {
        controller.enqueue(
          encoder.encode(
            `event: run.started\ndata: ${JSON.stringify({
              event: 'run.started',
              run_id: 'run-1',
              state: 'VALIDATING_INPUT',
              cycle: 0,
              agent: null,
              summary: 'Started',
              data: null,
            })}\n\n`
          )
        );
        controller.close();
      },
    });
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      new Response(incompleteStream, {
        status: 200,
        headers: { 'Content-Type': 'text/event-stream' },
      })
    );

    render(<App />);
    await user.click(screen.getByRole('button', { name: /Build My Event Plan/i }));

    await waitFor(() => {
      expect(screen.getByText(/Planning Workflow Error/i)).toBeInTheDocument();
      expect(screen.getByText(/closed unexpectedly/i)).toBeInTheDocument();
    });
  });

  it('generates formula-safe CSV, valid JSON, and valid ICS calendar exports', () => {
    const plan = makeMockPlan();
    const csv = buildScheduleCsv(plan);
    expect(csv).toContain("'=Venue & AV Setup");

    const ics = buildScheduleIcs(plan);
    expect(ics).toContain('BEGIN:VCALENDAR');
    expect(ics).toContain('BEGIN:VEVENT');
    expect(ics).toContain('SUMMARY:=Venue & AV Setup');

    const jsonText = buildPlanJson(plan, plan.checklist);
    expect(JSON.parse(jsonText)).toMatchObject({ run_id: 'run-test123', state: 'APPROVED' });
  });
});
