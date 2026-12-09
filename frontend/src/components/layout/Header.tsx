import { Layers } from 'lucide-react';
import React from 'react';
import type { ExecutionState } from '../../types/planning';
import { StatusBadge } from '../common/StatusBadge';

interface HeaderProps {
  executionState: ExecutionState;
  revisionCycle: number;
}

export const Header: React.FC<HeaderProps> = ({ executionState, revisionCycle }) => {
  return (
    <header className="no-print border-b border-[#E5E8F0] bg-white">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-4 sm:px-6 lg:px-8">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-[#17243A] text-white">
            <Layers className="h-5 w-5" aria-hidden="true" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-lg font-bold tracking-tight text-[#17243A]">TRIAD</h1>
              <span className="rounded bg-[#ECEEFF] px-2 py-0.5 text-xs font-medium text-[#3340B8]">
                AI Event Planning Command Center
              </span>
            </div>
            <p className="text-xs text-[#6B7280]">
              Three intelligent agents. One event plan. Fewer surprises.
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3" aria-live="polite">
          {revisionCycle > 0 && (
            <span className="rounded-md border border-[#E5E8F0] bg-[#F6F7FB] px-2.5 py-1 text-xs font-medium text-[#182235]">
              Revision Cycle {revisionCycle}/2
            </span>
          )}
          <StatusBadge status={executionState} />
        </div>
      </div>
    </header>
  );
};
