import React from 'react';
import type { ChecklistItem } from '../../types/planning';

interface ChecklistPanelProps {
  checklist: ChecklistItem[];
  onToggleTask: (taskId: string) => void;
}

const STAGES: Array<{ key: ChecklistItem['stage']; title: string }> = [
  { key: 'before_event', title: 'Before Event' },
  { key: 'event_day', title: 'Event Day' },
  { key: 'after_event', title: 'After Event' },
];

const PRIORITY_BADGES: Record<ChecklistItem['priority'], string> = {
  high: 'bg-red-50 text-red-800 border-red-200',
  medium: 'bg-[#F4B544]/20 text-[#7A5107] border-[#F4B544]/40',
  low: 'bg-[#F6F7FB] text-[#4B5563] border-[#E5E8F0]',
};

export const ChecklistPanel: React.FC<ChecklistPanelProps> = ({ checklist, onToggleTask }) => {
  const completedCount = checklist.filter((item) => item.completed).length;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-[#E5E8F0] bg-[#F6F7FB]/60 px-4 py-3">
        <div>
          <h3 className="text-sm font-semibold text-[#17243A]">Actionable Checklist</h3>
          <p className="text-xs text-[#6B7280]">
            Track readiness across pre-event preparation, event-day execution, and post-event
            wrap-up.
          </p>
        </div>
        <span
          aria-live="polite"
          className="rounded-full bg-[#ECEEFF] px-3 py-1 text-xs font-semibold text-[#3340B8]"
        >
          {completedCount} / {checklist.length} Completed
        </span>
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        {STAGES.map((stage) => {
          const stageItems = checklist.filter((item) => item.stage === stage.key);
          return (
            <section
              key={stage.key}
              aria-labelledby={`stage-${stage.key}`}
              className="rounded-lg border border-[#E5E8F0] bg-white p-4"
            >
              <div className="mb-3 flex items-center justify-between border-b border-[#E5E8F0] pb-2">
                <h4 id={`stage-${stage.key}`} className="text-sm font-semibold text-[#17243A]">
                  {stage.title}
                </h4>
                <span className="text-xs text-[#6B7280]">{stageItems.length} tasks</span>
              </div>

              {stageItems.length === 0 ? (
                <p className="text-xs text-[#6B7280]">No tasks assigned in this stage.</p>
              ) : (
                <ul className="space-y-2.5">
                  {stageItems.map((item) => (
                    <li
                      key={item.task_id}
                      className="rounded-md border border-[#E5E8F0] bg-[#F6F7FB]/40 p-2.5"
                    >
                      <label className="flex cursor-pointer items-start gap-2.5">
                        <input
                          type="checkbox"
                          checked={item.completed}
                          onChange={() => onToggleTask(item.task_id)}
                          className="triad-focus mt-0.5 h-4 w-4 rounded border-[#E5E8F0] accent-[#4F5FEA]"
                        />
                        <div className="min-w-0 flex-1">
                          <div className="flex flex-wrap items-center gap-1.5">
                            <span
                              className={`text-xs font-semibold ${
                                item.completed ? 'text-[#6B7280] line-through' : 'text-[#17243A]'
                              }`}
                            >
                              {item.task}
                            </span>
                            <span
                              className={`rounded border px-1.5 py-0.5 text-[10px] font-semibold uppercase ${PRIORITY_BADGES[item.priority]}`}
                            >
                              {item.priority}
                            </span>
                          </div>
                          <p className="mt-1 text-xs text-[#6B7280]">{item.description}</p>
                          <p className="mt-1 text-[11px] text-[#4B5563]">
                            Owner: {item.assigned_role} · Due: {item.due_date}
                          </p>
                        </div>
                      </label>
                    </li>
                  ))}
                </ul>
              )}
            </section>
          );
        })}
      </div>
    </div>
  );
};
