import { AlertCircle } from 'lucide-react';
import React, { useRef, useState } from 'react';
import { ExportBar } from '../components/common/ExportBar';
import { Header } from '../components/layout/Header';
import { AgentWorkflowPanel } from '../features/agent-workflow/AgentWorkflowPanel';
import { BudgetPanel } from '../features/budget/BudgetPanel';
import { ChecklistPanel } from '../features/checklist/ChecklistPanel';
import { EventBriefForm } from '../features/event-brief/EventBriefForm';
import { OverviewPanel } from '../features/event-brief/OverviewPanel';
import { ReviewPanel } from '../features/review/ReviewPanel';
import { SchedulePanel } from '../features/schedule/SchedulePanel';
import { useEventPlanner } from '../hooks/useEventPlanner';

type PlanTabId = 'overview' | 'schedule' | 'budget' | 'checklist' | 'review';

const TABS: Array<{ id: PlanTabId; label: string }> = [
  { id: 'overview', label: 'Overview' },
  { id: 'schedule', label: 'Schedule' },
  { id: 'budget', label: 'Budget' },
  { id: 'checklist', label: 'Checklist' },
  { id: 'review', label: 'Review' },
];

export const App: React.FC = () => {
  const {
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
  } = useEventPlanner();

  const [activeTab, setActiveTab] = useState<PlanTabId>('overview');
  const tabRefs = useRef<Array<HTMLButtonElement | null>>([]);

  const handleTabKeyDown = (event: React.KeyboardEvent<HTMLButtonElement>, index: number) => {
    let nextIndex: number | null = null;
    if (event.key === 'ArrowRight') {
      nextIndex = (index + 1) % TABS.length;
    } else if (event.key === 'ArrowLeft') {
      nextIndex = (index - 1 + TABS.length) % TABS.length;
    } else if (event.key === 'Home') {
      nextIndex = 0;
    } else if (event.key === 'End') {
      nextIndex = TABS.length - 1;
    }

    if (nextIndex !== null) {
      event.preventDefault();
      const nextTab = TABS[nextIndex];
      if (nextTab) {
        setActiveTab(nextTab.id);
        tabRefs.current[nextIndex]?.focus();
      }
    }
  };

  return (
    <div className="min-h-screen bg-[#F6F7FB] text-[#182235]">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-md focus:bg-[#17243A] focus:px-4 focus:py-2 focus:text-sm focus:font-semibold focus:text-white"
      >
        Skip to main content
      </a>

      <Header executionState={executionState} revisionCycle={revisionCycle} />

      <main id="main-content" className="mx-auto max-w-7xl space-y-6 px-4 py-6 sm:px-6 lg:px-8">
        <EventBriefForm isRunning={isRunning} onSubmitBrief={submitBrief} onCancelRun={cancelRun} />

        <AgentWorkflowPanel agentStatus={agentStatus} statusFeed={statusFeed} />

        {errorMessage && (
          <div
            role="alert"
            className="flex items-start gap-2.5 rounded-xl border border-red-300 bg-red-50 p-4 text-sm text-red-900"
          >
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-red-700" aria-hidden="true" />
            <div>
              <p className="font-semibold">Planning Workflow Error</p>
              <p className="mt-0.5 text-xs">{errorMessage}</p>
            </div>
          </div>
        )}

        {!plan && !isRunning && !errorMessage && (
          <section
            aria-label="Empty workspace notice"
            className="rounded-xl border border-dashed border-[#E5E8F0] bg-white p-8 text-center"
          >
            <h2 className="text-base font-semibold text-[#17243A]">No Event Plan Generated Yet</h2>
            <p className="mx-auto mt-1 max-w-md text-xs leading-relaxed text-[#4B5563]">
              Complete the four event brief fields above and click &ldquo;Build My Event Plan&rdquo;
              to launch Mastermind, Workhorse, and Devil&apos;s Advocate.
            </p>
          </section>
        )}

        {plan && (
          <section
            aria-labelledby="plan-results-heading"
            className="rounded-xl border border-[#E5E8F0] bg-white p-5 shadow-xs"
          >
            <div className="mb-4 flex flex-wrap items-center justify-between gap-3 border-b border-[#E5E8F0] pb-3">
              <h2 id="plan-results-heading" className="text-base font-semibold text-[#17243A]">
                Reviewed Event Plan
              </h2>

              <div
                role="tablist"
                aria-label="Event plan sections"
                className="flex flex-wrap gap-1.5"
              >
                {TABS.map((tab, idx) => {
                  const selected = activeTab === tab.id;
                  return (
                    <button
                      key={tab.id}
                      ref={(el) => {
                        tabRefs.current[idx] = el;
                      }}
                      id={`tab-${tab.id}`}
                      role="tab"
                      type="button"
                      tabIndex={selected ? 0 : -1}
                      aria-selected={selected}
                      aria-controls={`panel-${tab.id}`}
                      onClick={() => setActiveTab(tab.id)}
                      onKeyDown={(e) => handleTabKeyDown(e, idx)}
                      className={`triad-focus rounded-lg px-3.5 py-1.5 text-xs font-semibold ${
                        selected
                          ? 'bg-[#4F5FEA] text-white'
                          : 'bg-[#F6F7FB] text-[#182235] hover:bg-[#ECEEFF]'
                      }`}
                    >
                      {tab.label}
                    </button>
                  );
                })}
              </div>
            </div>

            <div
              id={`panel-${activeTab}`}
              role="tabpanel"
              tabIndex={0}
              aria-labelledby={`tab-${activeTab}`}
              className="triad-focus space-y-5 rounded-lg"
            >
              {activeTab === 'overview' && <OverviewPanel plan={plan} checklist={checklist} />}
              {activeTab === 'schedule' && (
                <SchedulePanel schedule={plan.schedule} timezone={plan.brief.timezone} />
              )}
              {activeTab === 'budget' && <BudgetPanel budget={plan.budget} />}
              {activeTab === 'checklist' && (
                <ChecklistPanel checklist={checklist} onToggleTask={toggleChecklistTask} />
              )}
              {activeTab === 'review' && (
                <ReviewPanel
                  state={plan.state}
                  revisionCount={plan.revision_count}
                  review={plan.review}
                  validation={plan.validation}
                />
              )}
            </div>

            <div className="mt-5">
              <ExportBar plan={plan} checklist={checklist} />
            </div>
          </section>
        )}
      </main>
    </div>
  );
};
