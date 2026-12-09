import { AlertTriangle, CheckCircle2, ShieldAlert } from 'lucide-react';
import React from 'react';
import type { DevilsAdvocateReview, ExecutionState, ValidationReport } from '../../types/planning';

interface ReviewPanelProps {
  state: ExecutionState;
  revisionCount: number;
  review: DevilsAdvocateReview;
  validation: ValidationReport;
}

const SEVERITY_BADGE: Record<string, string> = {
  critical: 'bg-red-50 text-red-800 border-red-200',
  high: 'bg-[#F4B544]/25 text-[#7A5107] border-[#F4B544]/40',
  medium: 'bg-[#ECEEFF] text-[#3340B8] border-[#4F5FEA]/30',
  low: 'bg-[#F6F7FB] text-[#4B5563] border-[#E5E8F0]',
};

export const ReviewPanel: React.FC<ReviewPanelProps> = ({
  state,
  revisionCount,
  review,
  validation,
}) => {
  const isApproved = state === 'APPROVED';

  return (
    <div className="space-y-4">
      <div
        className={`flex flex-wrap items-start justify-between gap-3 rounded-lg border p-4 ${
          isApproved ? 'border-[#21A68A]/35 bg-[#21A68A]/10' : 'border-[#F4B544]/50 bg-[#F4B544]/15'
        }`}
      >
        <div className="flex items-start gap-2.5">
          {isApproved ? (
            <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-[#136F5C]" aria-hidden="true" />
          ) : (
            <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-[#7A5107]" aria-hidden="true" />
          )}
          <div>
            <h3 className="text-sm font-bold text-[#17243A]">
              {isApproved
                ? 'Approved by Devil’s Advocate & Deterministic Validator'
                : 'Attention Required — Unresolved Review Issues'}
            </h3>
            <p className="mt-1 text-xs text-[#182235]">{review.final_recommendation}</p>
          </div>
        </div>
        <span className="rounded-md bg-white px-2.5 py-1 text-xs font-semibold text-[#17243A]">
          Revision Cycles: {revisionCount} / 2
        </span>
      </div>

      <section className="rounded-lg border border-[#E5E8F0] bg-white p-4">
        <div className="mb-2 flex items-center justify-between">
          <h4 className="flex items-center gap-1.5 text-sm font-semibold text-[#17243A]">
            <ShieldAlert className="h-4 w-4 text-[#4F5FEA]" aria-hidden="true" />
            <span>Devil&apos;s Advocate Audit Findings ({review.issues.length})</span>
          </h4>
          <span className="text-xs text-[#6B7280]">
            Deterministic checks: {validation.critical_count} critical, {validation.warning_count}{' '}
            warning(s)
          </span>
        </div>

        {review.issues.length === 0 && validation.issues.length === 0 ? (
          <p className="text-xs text-[#136F5C]">
            No timing conflicts, budget discrepancies, or missing critical logistics remain.
          </p>
        ) : (
          <div className="space-y-2.5">
            {review.issues.map((issue) => (
              <div
                key={issue.issue_id}
                className="rounded-md border border-[#E5E8F0] bg-[#F6F7FB]/50 p-3"
              >
                <div className="flex flex-wrap items-center gap-2">
                  <span
                    className={`rounded border px-1.5 py-0.5 text-[10px] font-bold uppercase ${SEVERITY_BADGE[issue.severity] ?? SEVERITY_BADGE.low}`}
                  >
                    {issue.severity}
                  </span>
                  <span className="text-xs font-semibold text-[#17243A]">
                    {issue.affected_item}
                  </span>
                  <span className="text-[11px] uppercase text-[#6B7280]">· {issue.area}</span>
                </div>
                <p className="mt-1 text-xs text-[#182235]">
                  <strong>Evidence:</strong> {issue.evidence}
                </p>
                <p className="mt-0.5 text-xs text-[#4B5563]">
                  <strong>Recommended Correction:</strong> {issue.recommended_correction}
                </p>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
};
