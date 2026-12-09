import path from 'node:path';

const { expect, test } = require(
  path.resolve(__dirname, '../../frontend/node_modules/@playwright/test')
) as typeof import('../../frontend/node_modules/@playwright/test');
const { default: AxeBuilder } = require(
  path.resolve(__dirname, '../../frontend/node_modules/@axe-core/playwright')
) as typeof import('../../frontend/node_modules/@axe-core/playwright');

function getFutureDateIso(daysAhead = 14): string {
  const target = new Date();
  target.setDate(target.getDate() + daysAhead);
  const y = target.getFullYear();
  const m = String(target.getMonth() + 1).padStart(2, '0');
  const d = String(target.getDate()).padStart(2, '0');
  return `${y}-${m}-${d}`;
}

const SAMPLE_EVENT_DATE = getFutureDateIso(14);

function buildBasePlan(state: 'APPROVED' | 'NEEDS_ATTENTION', revisionCount: number) {
  return {
    run_id: `run-e2e-${state.toLowerCase()}`,
    state,
    revision_count: revisionCount,
    brief: {
      event_type: 'Cloud Engineering Summit',
      event_date: SAMPLE_EVENT_DATE,
      total_budget_inr: 500000,
      guest_count: 150,
      duration_hours: 6,
      start_time: '09:00',
      timezone: 'Asia/Kolkata',
      venue_context: 'Main Auditorium',
    },
    mastermind: {
      planning_objectives: ['Deliver smooth engineering summit under INR 5,00,000.'],
      task_breakdown: [
        {
          task_id: 'T1',
          title: 'Stage AV setup',
          owner_role: 'Venue Lead',
          depends_on: [],
          resources: ['Projector', 'Mics'],
          stage: 'before_event',
        },
      ],
      responsibility_assignments: [
        { role: 'Venue Lead', responsibilities: ['Stage & AV readiness'] },
      ],
      dependencies: ['AV check completes before check-in'],
      required_resources: ['Auditorium', 'Badges'],
      constraints: ['Strict 17:00 venue close'],
      initial_risk_considerations: ['Registration desk queue spike'],
    },
    schedule: [
      {
        item_id: 'SCH-1',
        activity: 'Stage & AV Rigging Setup',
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
        activity: 'Opening Keynote',
        start_time: '09:00',
        end_time: '10:30',
        start_iso: '2026-11-20T09:00:00+05:30',
        end_iso: '2026-11-20T10:30:00+05:30',
        duration_minutes: 90,
        assigned_role: 'Operations Lead',
        dependencies: ['SCH-1'],
        resources: ['Main Hall'],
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
          allocation_weight: 85,
          amount_paise: 42500000,
          amount_inr: 425000,
          percentage: 85,
          reason: 'Auditorium and AV team',
          essential: true,
          is_contingency: false,
        },
        {
          category: 'Contingency Reserve',
          allocation_weight: 15,
          amount_paise: 7500000,
          amount_inr: 75000,
          percentage: 15,
          reason: 'Reserve for contingencies',
          essential: true,
          is_contingency: true,
        },
      ],
    },
    checklist: [
      {
        task_id: 'CHK-1',
        task: 'Sign hall agreement',
        description: 'Confirm auditorium access.',
        priority: 'high',
        assigned_role: 'Venue Lead',
        due_date: '2026-11-05',
        stage: 'before_event',
        dependencies: [],
        completed: false,
      },
      {
        task_id: 'CHK-2',
        task: 'Test check-in tablets',
        description: 'Verify Wi-Fi backup.',
        priority: 'high',
        assigned_role: 'Operations Lead',
        due_date: '2026-11-20',
        stage: 'event_day',
        dependencies: ['CHK-1'],
        completed: false,
      },
      {
        task_id: 'CHK-3',
        task: 'Reconcile invoices',
        description: 'Close vendor ledger.',
        priority: 'medium',
        assigned_role: 'Operations Lead',
        due_date: '2026-11-22',
        stage: 'after_event',
        dependencies: ['CHK-2'],
        completed: false,
      },
    ],
    validation: {
      passed: state === 'APPROVED',
      critical_count: state === 'APPROVED' ? 0 : 1,
      warning_count: 0,
      issues:
        state === 'APPROVED'
          ? []
          : [
              {
                code: 'SCHEDULE_OVERLAP',
                severity: 'critical',
                area: 'schedule',
                affected_item: 'SCH-1 & SCH-2',
                message: 'Schedule overlap remained after 2 revision cycles.',
              },
            ],
    },
    review: {
      review_status: state === 'APPROVED' ? 'approved' : 'revision_required',
      issues:
        state === 'APPROVED'
          ? []
          : [
              {
                issue_id: 'DET-1',
                area: 'schedule',
                severity: 'critical',
                affected_item: 'SCH-1 & SCH-2',
                evidence: 'Schedule overlap persisted.',
                recommended_correction: 'Separate start times.',
              },
            ],
      correction_instructions: state === 'APPROVED' ? [] : ['Separate overlapping activities.'],
      final_recommendation:
        state === 'APPROVED'
          ? 'Plan passed all checks.'
          : 'Plan requires manual organizer review before use.',
    },
    agent_traces: [
      {
        agent: 'mastermind',
        cycle: 0,
        status: 'completed',
        summary: 'Completed strategy.',
        duration_ms: 210,
      },
    ],
    privacy_notice:
      'Event parameters were processed by TRIAD backend orchestration and sent to Gemini.',
  };
}

function serializeSse(events: Array<Record<string, unknown>>): string {
  return events.map((ev) => `event: ${String(ev.event)}\ndata: ${JSON.stringify(ev)}\n\n`).join('');
}

test.describe('TRIAD End-to-End Journeys & Accessibility', () => {
  test('1. Successful plan & export flow + Axe WCAG check', async ({ page }) => {
    const plan = buildBasePlan('APPROVED', 0);
    await page.route('**/api/v1/plans/stream', async (route) => {
      await route.fulfill({
        status: 200,
        headers: { 'content-type': 'text/event-stream' },
        body: serializeSse([
          {
            event: 'run.started',
            run_id: plan.run_id,
            state: 'VALIDATING_INPUT',
            cycle: 0,
            agent: null,
            summary: 'Run started.',
            data: null,
          },
          {
            event: 'plan.completed',
            run_id: plan.run_id,
            state: 'APPROVED',
            cycle: 0,
            agent: null,
            summary: 'Plan approved.',
            data: plan,
          },
        ]),
      });
    });

    await page.goto('/');
    await page.getByRole('button', { name: /Build My Event Plan/i }).click();

    await expect(page.getByRole('heading', { name: 'Reviewed Event Plan' })).toBeVisible();

    // Verify all 5 tabs via keyboard navigation and run Axe WCAG scan across every tab view
    const tabNames = ['Overview', 'Schedule', 'Budget', 'Checklist', 'Review'] as const;
    for (let i = 0; i < tabNames.length; i++) {
      const a11yScan = await new AxeBuilder({ page }).analyze();
      expect(a11yScan.violations).toEqual([]);
      if (i < tabNames.length - 1) {
        await page.getByRole('tab', { name: tabNames[i] }).focus();
        await page.keyboard.press('ArrowRight');
      }
    }

    await page.getByRole('tab', { name: 'Schedule' }).click();
    await expect(page.getByText('Opening Keynote')).toBeVisible();

    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: 'Export CSV' }).click();
    const download = await downloadPromise;
    expect(download.suggestedFilename()).toContain(`triad-schedule-${SAMPLE_EVENT_DATE}.csv`);
  });

  test('2. Plan requiring revision transitions cleanly to Approved', async ({ page }) => {
    const plan = buildBasePlan('APPROVED', 1);
    await page.route('**/api/v1/plans/stream', async (route) => {
      await route.fulfill({
        status: 200,
        headers: { 'content-type': 'text/event-stream' },
        body: serializeSse([
          {
            event: 'revision.started',
            run_id: plan.run_id,
            state: 'REVISION_REQUIRED',
            cycle: 1,
            agent: 'workhorse',
            summary: 'Revision cycle 1 started.',
            data: null,
          },
          {
            event: 'plan.completed',
            run_id: plan.run_id,
            state: 'APPROVED',
            cycle: 1,
            agent: null,
            summary: 'Approved after revision.',
            data: plan,
          },
        ]),
      });
    });

    await page.goto('/');
    await page.getByRole('button', { name: /Build My Event Plan/i }).click();
    await expect(page.getByText('Revision Cycle 1/2')).toBeVisible();
    await page.getByRole('tab', { name: 'Review' }).click();
    await expect(page.getByText(/Revision Cycles: 1 \/ 2/)).toBeVisible();
  });

  test('3. Unapproved plan surfaces Needs Attention honestly', async ({ page }) => {
    const plan = buildBasePlan('NEEDS_ATTENTION', 2);
    await page.route('**/api/v1/plans/stream', async (route) => {
      await route.fulfill({
        status: 200,
        headers: { 'content-type': 'text/event-stream' },
        body: serializeSse([
          {
            event: 'plan.completed',
            run_id: plan.run_id,
            state: 'NEEDS_ATTENTION',
            cycle: 2,
            agent: null,
            summary: 'Finished with unresolved critical issues.',
            data: plan,
          },
        ]),
      });
    });

    await page.goto('/');
    await page.getByRole('button', { name: /Build My Event Plan/i }).click();
    await expect(page.getByText('Needs Attention').first()).toBeVisible();
    await page.getByRole('tab', { name: 'Review' }).click();
    await expect(page.getByText(/Unresolved Review Issues/i)).toBeVisible();
  });

  test('4. Agent failure displays safe error banner', async ({ page }) => {
    await page.route('**/api/v1/plans/stream', async (route) => {
      await route.fulfill({
        status: 503,
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ detail: 'GEMINI_API_KEY is not configured on backend.' }),
      });
    });

    await page.goto('/');
    await page.getByRole('button', { name: /Build My Event Plan/i }).click();
    await expect(page.getByText('Planning Workflow Error')).toBeVisible();
    await expect(page.getByText(/GEMINI_API_KEY is not configured/i)).toBeVisible();
  });

  test('5. Invalid form blocks submission with accessible error', async ({ page }) => {
    await page.goto('/');
    await page.getByLabel(/Guest/i).fill('0');
    await page.getByRole('button', { name: /Build My Event Plan/i }).click();
    await expect(page.getByText(/At least 1 guest is required/i)).toBeVisible();
  });
});
