import { AlertTriangle, CheckCircle2, Clock, Loader2, RefreshCw, XCircle } from 'lucide-react';
import React from 'react';
import type { AgentCardStatus, ExecutionState } from '../../types/planning';

interface StatusBadgeProps {
  status: AgentCardStatus | ExecutionState;
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({ status }) => {
  switch (status) {
    case 'APPROVED':
    case 'completed':
      return (
        <span className="inline-flex items-center gap-1.5 rounded-full border border-[#21A68A]/30 bg-[#21A68A]/10 px-2.5 py-0.5 text-xs font-semibold text-[#136F5C]">
          <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
          <span>{status === 'APPROVED' ? 'Approved' : 'Completed'}</span>
        </span>
      );
    case 'NEEDS_ATTENTION':
      return (
        <span className="inline-flex items-center gap-1.5 rounded-full border border-[#F4B544]/50 bg-[#F4B544]/20 px-2.5 py-0.5 text-xs font-semibold text-[#7A5107]">
          <AlertTriangle className="h-3.5 w-3.5" aria-hidden="true" />
          <span>Needs Attention</span>
        </span>
      );
    case 'revising':
    case 'REVISION_REQUIRED':
    case 'REWORKING':
      return (
        <span className="inline-flex items-center gap-1.5 rounded-full border border-[#F4B544]/50 bg-[#F4B544]/20 px-2.5 py-0.5 text-xs font-semibold text-[#7A5107]">
          <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
          <span>Revising</span>
        </span>
      );
    case 'running':
    case 'VALIDATING_INPUT':
    case 'PLANNING':
    case 'EXECUTING':
    case 'VALIDATING':
    case 'REVIEWING':
      return (
        <span className="inline-flex items-center gap-1.5 rounded-full border border-[#4F5FEA]/30 bg-[#ECEEFF] px-2.5 py-0.5 text-xs font-semibold text-[#3340B8]">
          <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
          <span>Running</span>
        </span>
      );
    case 'FAILED':
    case 'failed':
      return (
        <span className="inline-flex items-center gap-1.5 rounded-full border border-red-300 bg-red-50 px-2.5 py-0.5 text-xs font-semibold text-red-800">
          <XCircle className="h-3.5 w-3.5" aria-hidden="true" />
          <span>Failed</span>
        </span>
      );
    case 'CANCELLED':
      return (
        <span className="inline-flex items-center gap-1.5 rounded-full border border-[#E5E8F0] bg-[#F6F7FB] px-2.5 py-0.5 text-xs font-semibold text-[#4B5563]">
          <XCircle className="h-3.5 w-3.5" aria-hidden="true" />
          <span>Cancelled</span>
        </span>
      );
    default:
      return (
        <span className="inline-flex items-center gap-1.5 rounded-full border border-[#E5E8F0] bg-[#F6F7FB] px-2.5 py-0.5 text-xs font-semibold text-[#4B5563]">
          <Clock className="h-3.5 w-3.5" aria-hidden="true" />
          <span>Idle</span>
        </span>
      );
  }
};
