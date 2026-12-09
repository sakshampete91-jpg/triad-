import { Calendar, FileJson, FileSpreadsheet, Printer } from 'lucide-react';
import React from 'react';
import type { ChecklistItem, EventPlanResponse } from '../../types/planning';
import { exportPlanJson, exportScheduleCsv, exportScheduleIcs } from '../../utils/exporters';

interface ExportBarProps {
  plan: EventPlanResponse;
  checklist: ChecklistItem[];
}

export const ExportBar: React.FC<ExportBarProps> = ({ plan, checklist }) => {
  return (
    <div
      role="region"
      aria-label="Export reviewed event plan"
      className="no-print flex flex-wrap items-center justify-between gap-3 border-t border-[#E5E8F0] pt-4"
    >
      <p className="text-xs text-[#4B5563]">{plan.privacy_notice}</p>

      <div className="flex flex-wrap items-center gap-2">
        <button
          type="button"
          onClick={() => exportPlanJson(plan, checklist)}
          className="triad-focus inline-flex items-center gap-1.5 rounded-lg border border-[#E5E8F0] bg-white px-3 py-1.5 text-xs font-semibold text-[#17243A] hover:bg-[#F6F7FB]"
        >
          <FileJson className="h-3.5 w-3.5 text-[#4F5FEA]" aria-hidden="true" />
          <span>Export JSON</span>
        </button>

        <button
          type="button"
          onClick={() => exportScheduleCsv(plan)}
          className="triad-focus inline-flex items-center gap-1.5 rounded-lg border border-[#E5E8F0] bg-white px-3 py-1.5 text-xs font-semibold text-[#17243A] hover:bg-[#F6F7FB]"
        >
          <FileSpreadsheet className="h-3.5 w-3.5 text-[#21A68A]" aria-hidden="true" />
          <span>Export CSV</span>
        </button>

        <button
          type="button"
          onClick={() => exportScheduleIcs(plan)}
          className="triad-focus inline-flex items-center gap-1.5 rounded-lg border border-[#E5E8F0] bg-white px-3 py-1.5 text-xs font-semibold text-[#17243A] hover:bg-[#F6F7FB]"
        >
          <Calendar className="h-3.5 w-3.5 text-[#4F5FEA]" aria-hidden="true" />
          <span>Export ICS</span>
        </button>

        <button
          type="button"
          onClick={() => window.print()}
          className="triad-focus inline-flex items-center gap-1.5 rounded-lg bg-[#17243A] px-3 py-1.5 text-xs font-semibold text-white hover:bg-[#233654]"
        >
          <Printer className="h-3.5 w-3.5" aria-hidden="true" />
          <span>Print / Save PDF</span>
        </button>
      </div>
    </div>
  );
};
