import React from 'react';
import { StatusBadge } from '../../components/common/StatusBadge';
import type { ChecklistItem, EventPlanResponse } from '../../types/planning';
import { formatInr } from '../../utils/formatters';

interface OverviewPanelProps {
  plan: EventPlanResponse;
  checklist: ChecklistItem[];
}

export const OverviewPanel: React.FC<OverviewPanelProps> = ({ plan, checklist }) => {
  const completedCount = checklist.filter((c) => c.completed).length;

  return (
    <div className="space-y-5">
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-lg border border-[#E5E8F0] bg-[#F6F7FB]/50 p-4">
          <p className="text-xs font-medium text-[#6B7280]">Event</p>
          <p className="mt-1 text-base font-bold text-[#17243A]">{plan.brief.event_type}</p>
          <p className="mt-0.5 text-xs text-[#6B7280]">
            {plan.brief.event_date} · {plan.brief.timezone}
          </p>
        </div>

        <div className="rounded-lg border border-[#E5E8F0] bg-[#F6F7FB]/50 p-4">
          <p className="text-xs font-medium text-[#6B7280]">Total Budget</p>
          <p className="mt-1 text-base font-bold text-[#17243A]">
            {formatInr(plan.budget.total_budget_inr)}
          </p>
          <p className="mt-0.5 text-xs text-[#6B7280]">
            {formatInr(plan.budget.cost_per_guest_inr)} per guest
          </p>
        </div>

        <div className="rounded-lg border border-[#E5E8F0] bg-[#F6F7FB]/50 p-4">
          <p className="text-xs font-medium text-[#6B7280]">Guests &amp; Checklist</p>
          <p className="mt-1 text-base font-bold text-[#17243A]">
            {plan.brief.guest_count.toLocaleString()} guests
          </p>
          <p className="mt-0.5 text-xs text-[#6B7280]">
            {completedCount} of {checklist.length} tasks done
          </p>
        </div>

        <div className="rounded-lg border border-[#E5E8F0] bg-[#F6F7FB]/50 p-4">
          <p className="text-xs font-medium text-[#6B7280]">Approval Status</p>
          <div className="mt-1.5">
            <StatusBadge status={plan.state} />
          </div>
          <p className="mt-1 text-xs text-[#6B7280]">Revisions run: {plan.revision_count} / 2</p>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        <section className="rounded-lg border border-[#E5E8F0] p-4">
          <h3 className="text-sm font-semibold text-[#17243A]">Mastermind Strategic Objectives</h3>
          <ul className="mt-2 list-disc space-y-1.5 pl-5 text-sm text-[#182235]">
            {plan.mastermind.planning_objectives.map((obj, idx) => (
              <li key={idx}>{obj}</li>
            ))}
          </ul>

          <h4 className="mt-4 text-xs font-semibold uppercase tracking-wide text-[#6B7280]">
            Initial Risk Considerations
          </h4>
          <ul className="mt-1.5 list-disc space-y-1 pl-5 text-xs text-[#182235]">
            {plan.mastermind.initial_risk_considerations.map((risk, idx) => (
              <li key={idx}>{risk}</li>
            ))}
          </ul>
        </section>

        <section className="rounded-lg border border-[#E5E8F0] p-4">
          <h3 className="text-sm font-semibold text-[#17243A]">
            Roles &amp; Execution Audit Trail
          </h3>
          <div className="mt-2 space-y-2">
            {plan.mastermind.responsibility_assignments.map((assign) => (
              <div
                key={assign.role}
                className="rounded-md border border-[#E5E8F0] bg-[#F6F7FB]/50 px-3 py-2"
              >
                <p className="text-xs font-semibold text-[#17243A]">{assign.role}</p>
                <p className="text-xs text-[#6B7280]">{assign.responsibilities.join(' · ')}</p>
              </div>
            ))}
          </div>

          <h4 className="mt-4 text-xs font-semibold uppercase tracking-wide text-[#6B7280]">
            Orchestration Trace
          </h4>
          <ol className="mt-1.5 space-y-1 text-xs text-[#182235]">
            {plan.agent_traces.map((trace, idx) => (
              <li key={idx} className="flex items-center justify-between gap-2">
                <span>
                  <strong>{trace.agent}</strong> (cycle {trace.cycle}): {trace.summary}
                </span>
                {trace.duration_ms !== null && (
                  <span className="shrink-0 text-[#6B7280]">{trace.duration_ms}ms</span>
                )}
              </li>
            ))}
          </ol>
        </section>
      </div>
    </div>
  );
};
