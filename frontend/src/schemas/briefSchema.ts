import { z } from 'zod';

export function getTodayIsoDate(): string {
  const now = new Date();
  const year = now.getFullYear();
  const month = String(now.getMonth() + 1).padStart(2, '0');
  const day = String(now.getDate()).padStart(2, '0');
  return `${year}-${month}-${day}`;
}

export function getDefaultEventDate(daysAhead = 14): string {
  const target = new Date();
  target.setDate(target.getDate() + daysAhead);
  const year = target.getFullYear();
  const month = String(target.getMonth() + 1).padStart(2, '0');
  const day = String(target.getDate()).padStart(2, '0');
  return `${year}-${month}-${day}`;
}

export const eventBriefSchema = z.object({
  event_type: z
    .string()
    .trim()
    .min(2, 'Enter an event type (at least 2 characters).')
    .max(120, 'Event type must be 120 characters or fewer.'),
  event_date: z
    .string()
    .regex(/^\d{4}-\d{2}-\d{2}$/, 'Select a valid event date (YYYY-MM-DD).')
    .refine((val) => val >= getTodayIsoDate(), {
      message: 'Event date cannot be in the past.',
    }),
  total_budget_inr: z.coerce
    .number({ message: 'Enter a valid numeric budget in INR.' })
    .min(1000, 'Minimum budget is ₹1,000.')
    .max(100000000, 'Budget cannot exceed ₹10,00,00,000.'),
  guest_count: z.coerce
    .number({ message: 'Enter a valid guest count.' })
    .int('Guest count must be a whole number.')
    .min(1, 'At least 1 guest is required.')
    .max(100000, 'Guest count cannot exceed 100,000.'),
  duration_hours: z.coerce
    .number({ message: 'Enter a valid duration in hours.' })
    .min(1, 'Duration must be at least 1 hour.')
    .max(24, 'Single-day schedule duration cannot exceed 24 hours.'),
  start_time: z
    .string()
    .regex(/^(?:[01]\d|2[0-3]):[0-5]\d$/, 'Start time must use 24-hour HH:MM format.'),
  timezone: z.string().trim().min(3, 'Provide a valid IANA timezone.').max(64),
  venue_context: z
    .string()
    .trim()
    .max(240, 'Venue context must be 240 characters or fewer.')
    .optional(),
});

export type EventBriefFormValues = z.infer<typeof eventBriefSchema>;
