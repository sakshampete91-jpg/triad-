import { BrainCircuit, Cog, ShieldAlert } from 'lucide-react';
import React from 'react';
import { StatusBadge } from '../../components/common/StatusBadge';
import type { AgentStatusState } from '../../types/planning';

interface AgentWorkflowPanelProps {
  agentStatus: AgentStatusState;
  statusFeed: string[];
}

export const AgentWorkflowPanel: React.FC<AgentWorkflowPanelProps> = ({
  agentStatus,
  statusFeed,
}) => {
  const agents = [
    {
      key: 'mastermind' as const,
      title: 'Mastermind',
      role: 'Agent 1 · Strategic Planner',
      icon: BrainCircuit,
      state: agentStatus.mastermind,
    },
    {
      key: 'workhorse' as const,
      title: 'Workhorse',
      role: 'Agent 2 · Tactical Execution',
      icon: Cog,
      state: agentStatus.workhorse,
    },
    {
      key: 'devils_advocate' as const,
      title: "Devil's Advocate",
      role: 'Agent 3 · Independent Quality Review',
      icon: ShieldAlert,
      state: agentStatus.devils_advocate,
    },
  ];

  return (
    <section
      aria-labelledby="workflow-heading"
      className="no-print rounded-xl border border-[#E5E8F0] bg-white p-5 shadow-xs"
    >
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <h2 id="workflow-heading" className="text-base font-semibold text-[#17243A]">
          Three-Agent Execution Pipeline
        </h2>
        <span className="text-xs text-[#6B7280]">
          Bounded quality review · Max 2 revision cycles
        </span>
      </div>

      <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
        {agents.map((agent) => {
          const Icon = agent.icon;
          return (
            <article
              key={agent.key}
              className="rounded-lg border border-[#E5E8F0] bg-[#F6F7FB]/50 p-3.5"
            >
              <div className="flex items-start justify-between gap-2">
                <div className="flex items-center gap-2">
                  <div className="flex h-8 w-8 items-center justify-center rounded-md bg-[#ECEEFF] text-[#4F5FEA]">
                    <Icon className="h-4 w-4" aria-hidden="true" />
                  </div>
                  <div>
                    <h3 className="text-sm font-semibold text-[#17243A]">{agent.title}</h3>
                    <p className="text-[11px] text-[#6B7280]">{agent.role}</p>
                  </div>
                </div>
                <StatusBadge status={agent.state.status} />
              </div>
              <p className="mt-2.5 text-xs leading-relaxed text-[#182235]">{agent.state.summary}</p>
            </article>
          );
        })}
      </div>

      {statusFeed.length > 0 && (
        <div
          aria-live="polite"
          className="mt-3 rounded-lg border border-[#E5E8F0] bg-[#F6F7FB] px-3 py-2 text-xs text-[#182235]"
        >
          <span className="font-semibold text-[#17243A]">Latest orchestration update: </span>
          <span>{statusFeed[statusFeed.length - 1]}</span>
        </div>
      )}
    </section>
  );
};
