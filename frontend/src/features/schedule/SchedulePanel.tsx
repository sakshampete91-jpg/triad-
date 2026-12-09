import React from 'react';
import type { ScheduleItem } from '../../types/planning';
import { formatDuration } from '../../utils/formatters';

interface SchedulePanelProps {
  schedule: ScheduleItem[];
  timezone: string;
}

const KIND_STYLES: Record<ScheduleItem['kind'], string> = {
  setup: 'bg-[#ECEEFF] text-[#3340B8]',
  core: 'bg-[#21A68A]/15 text-[#136F5C]',
  buffer: 'bg-[#F4B544]/20 text-[#7A5107]',
  cleanup: 'bg-[#F6F7FB] text-[#374151]',
};

export const SchedulePanel: React.FC<SchedulePanelProps> = ({ schedule, timezone }) => {
  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-semibold text-[#17243A]">
          Chronological Schedule ({timezone})
        </h3>
        <span className="text-xs text-[#4B5563]">{schedule.length} scheduled blocks</span>
      </div>

      <div className="overflow-x-auto rounded-lg border border-[#E5E8F0]">
        <table className="w-full border-collapse text-left text-sm">
          <caption className="sr-only">
            Chronological event schedule in {timezone} showing time, duration, activity, phase,
            assigned role, and resources
          </caption>
          <thead>
            <tr className="border-b border-[#E5E8F0] bg-[#F6F7FB] text-xs font-semibold text-[#17243A]">
              <th scope="col" className="px-3.5 py-2.5">
                Time
              </th>
              <th scope="col" className="px-3.5 py-2.5">
                Duration
              </th>
              <th scope="col" className="px-3.5 py-2.5">
                Activity
              </th>
              <th scope="col" className="px-3.5 py-2.5">
                Phase
              </th>
              <th scope="col" className="px-3.5 py-2.5">
                Assigned Role
              </th>
              <th scope="col" className="px-3.5 py-2.5">
                Resources &amp; Dependencies
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#E5E8F0] bg-white">
            {schedule.map((item) => (
              <tr key={item.item_id}>
                <td className="whitespace-nowrap px-3.5 py-3 font-mono text-xs font-semibold text-[#17243A]">
                  {item.start_time} – {item.end_time}
                </td>
                <td className="whitespace-nowrap px-3.5 py-3 text-xs text-[#4B5563]">
                  {formatDuration(item.duration_minutes)}
                </td>
                <td className="px-3.5 py-3 font-medium text-[#182235]">
                  <div>{item.activity}</div>
                  <div className="text-[11px] text-[#4B5563]">{item.item_id}</div>
                </td>
                <td className="whitespace-nowrap px-3.5 py-3">
                  <span
                    className={`inline-block rounded-full px-2 py-0.5 text-[11px] font-semibold capitalize ${KIND_STYLES[item.kind]}`}
                  >
                    {item.kind}
                  </span>
                </td>
                <td className="px-3.5 py-3 text-xs text-[#182235]">{item.assigned_role}</td>
                <td className="px-3.5 py-3 text-xs text-[#4B5563]">
                  {item.resources.length > 0 && <div>Resources: {item.resources.join(', ')}</div>}
                  {item.dependencies.length > 0 && <div>After: {item.dependencies.join(', ')}</div>}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
