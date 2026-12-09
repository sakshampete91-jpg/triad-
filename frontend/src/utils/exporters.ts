import type { ChecklistItem, EventPlanResponse } from '../types/planning';
import { escapeCsvCell, escapeIcsText, isoToIcsUtc } from './formatters';

function triggerDownload(content: string, filename: string, mimeType: string): void {
  const blob = new Blob([content], { type: mimeType });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}

export function buildPlanJson(plan: EventPlanResponse, checklist: ChecklistItem[]): string {
  return JSON.stringify(
    {
      ...plan,
      checklist,
      exported_at: new Date().toISOString(),
    },
    null,
    2
  );
}

export function buildScheduleCsv(plan: EventPlanResponse): string {
  const headers = [
    'Item ID',
    'Activity',
    'Kind',
    'Start Time',
    'End Time',
    'Duration (min)',
    'Assigned Role',
    'Dependencies',
    'Resources',
  ];
  const rows = plan.schedule.map((item) =>
    [
      item.item_id,
      item.activity,
      item.kind,
      item.start_time,
      item.end_time,
      String(item.duration_minutes),
      item.assigned_role,
      item.dependencies.join('; '),
      item.resources.join('; '),
    ]
      .map(escapeCsvCell)
      .join(',')
  );
  return [headers.map(escapeCsvCell).join(','), ...rows].join('\n');
}

export function buildScheduleIcs(plan: EventPlanResponse): string {
  const lines = [
    'BEGIN:VCALENDAR',
    'VERSION:2.0',
    'PRODID:-//TRIAD//AI Event Planning Command Center//EN',
    'CALSCALE:GREGORIAN',
  ];

  for (const item of plan.schedule) {
    lines.push(
      'BEGIN:VEVENT',
      `UID:${plan.run_id}-${item.item_id}@triad.local`,
      `DTSTAMP:${isoToIcsUtc(new Date().toISOString())}`,
      `DTSTART:${isoToIcsUtc(item.start_iso)}`,
      `DTEND:${isoToIcsUtc(item.end_iso)}`,
      `SUMMARY:${escapeIcsText(item.activity)}`,
      `DESCRIPTION:${escapeIcsText(`Role: ${item.assigned_role} | Kind: ${item.kind}`)}`,
      'END:VEVENT'
    );
  }

  lines.push('END:VCALENDAR');
  return lines.join('\r\n');
}

export function exportPlanJson(plan: EventPlanResponse, checklist: ChecklistItem[]): void {
  triggerDownload(
    buildPlanJson(plan, checklist),
    `triad-plan-${plan.brief.event_date}.json`,
    'application/json;charset=utf-8'
  );
}

export function exportScheduleCsv(plan: EventPlanResponse): void {
  triggerDownload(
    buildScheduleCsv(plan),
    `triad-schedule-${plan.brief.event_date}.csv`,
    'text/csv;charset=utf-8'
  );
}

export function exportScheduleIcs(plan: EventPlanResponse): void {
  triggerDownload(
    buildScheduleIcs(plan),
    `triad-schedule-${plan.brief.event_date}.ics`,
    'text/calendar;charset=utf-8'
  );
}
