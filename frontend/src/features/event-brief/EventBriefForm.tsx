import { zodResolver } from '@hookform/resolvers/zod';
import { Play, Square } from 'lucide-react';
import React, { useState } from 'react';
import { useForm, type Resolver } from 'react-hook-form';
import {
  eventBriefSchema,
  getDefaultEventDate,
  getTodayIsoDate,
  type EventBriefFormValues,
} from '../../schemas/briefSchema';
import type { EventBriefInput } from '../../types/planning';

interface EventBriefFormProps {
  isRunning: boolean;
  onSubmitBrief: (brief: EventBriefInput) => Promise<void>;
  onCancelRun: () => void;
}

export const EventBriefForm: React.FC<EventBriefFormProps> = ({
  isRunning,
  onSubmitBrief,
  onCancelRun,
}) => {
  const [optionalOpen, setOptionalOpen] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<EventBriefFormValues>({
    resolver: zodResolver(eventBriefSchema) as Resolver<EventBriefFormValues>,
    defaultValues: {
      event_type: 'Annual Product Summit',
      event_date: getDefaultEventDate(14),
      total_budget_inr: 500000,
      guest_count: 150,
      duration_hours: 6,
      start_time: '09:00',
      timezone: 'Asia/Kolkata',
      venue_context: '',
    },
  });

  const hasOptionalError = Boolean(
    errors.duration_hours || errors.start_time || errors.timezone || errors.venue_context
  );

  const handleValidSubmit = async (values: EventBriefFormValues) => {
    await onSubmitBrief({
      event_type: values.event_type,
      event_date: values.event_date,
      total_budget_inr: Number(values.total_budget_inr),
      guest_count: Number(values.guest_count),
      duration_hours: Number(values.duration_hours),
      start_time: values.start_time,
      timezone: values.timezone,
      venue_context: values.venue_context?.trim() ? values.venue_context.trim() : null,
    });
  };

  return (
    <section
      aria-labelledby="brief-heading"
      className="no-print rounded-xl border border-[#E5E8F0] bg-white p-5 shadow-xs"
    >
      <div className="mb-4">
        <h2 id="brief-heading" className="text-base font-semibold text-[#17243A]">
          Event Brief
        </h2>
        <p className="mt-0.5 text-xs text-[#6B7280]">
          Enter your four core event requirements. Mastermind, Workhorse, and Devil&apos;s Advocate
          will plan, calculate, and review your schedule, budget, and checklist.
        </p>
      </div>

      <form
        onSubmit={(e) => {
          void handleSubmit(handleValidSubmit)(e);
        }}
        noValidate
        className="space-y-4"
      >
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <label htmlFor="event_type" className="mb-1 block text-xs font-semibold text-[#182235]">
              Event Type <span className="text-red-700">*</span>
            </label>
            <input
              id="event_type"
              type="text"
              placeholder="e.g., Tech Conference, Wedding Reception"
              aria-invalid={Boolean(errors.event_type)}
              aria-describedby={errors.event_type ? 'event_type_err' : undefined}
              disabled={isRunning}
              className="triad-focus w-full rounded-lg border border-[#E5E8F0] bg-white px-3 py-2 text-sm text-[#182235] disabled:bg-[#F6F7FB]"
              {...register('event_type')}
            />
            {errors.event_type && (
              <p id="event_type_err" role="alert" className="mt-1 text-xs text-red-700">
                {errors.event_type.message}
              </p>
            )}
          </div>

          <div>
            <label htmlFor="event_date" className="mb-1 block text-xs font-semibold text-[#182235]">
              Event Date <span className="text-red-700">*</span>
            </label>
            <input
              id="event_date"
              type="date"
              min={getTodayIsoDate()}
              aria-invalid={Boolean(errors.event_date)}
              aria-describedby={errors.event_date ? 'event_date_err' : undefined}
              disabled={isRunning}
              className="triad-focus w-full rounded-lg border border-[#E5E8F0] bg-white px-3 py-2 text-sm text-[#182235] disabled:bg-[#F6F7FB]"
              {...register('event_date')}
            />
            {errors.event_date && (
              <p id="event_date_err" role="alert" className="mt-1 text-xs text-red-700">
                {errors.event_date.message}
              </p>
            )}
          </div>

          <div>
            <label
              htmlFor="total_budget_inr"
              className="mb-1 block text-xs font-semibold text-[#182235]"
            >
              Total Budget (INR) <span className="text-red-700">*</span>
            </label>
            <input
              id="total_budget_inr"
              type="number"
              min={1000}
              step={100}
              aria-invalid={Boolean(errors.total_budget_inr)}
              aria-describedby={errors.total_budget_inr ? 'total_budget_err' : undefined}
              disabled={isRunning}
              className="triad-focus w-full rounded-lg border border-[#E5E8F0] bg-white px-3 py-2 text-sm text-[#182235] disabled:bg-[#F6F7FB]"
              {...register('total_budget_inr')}
            />
            {errors.total_budget_inr && (
              <p id="total_budget_err" role="alert" className="mt-1 text-xs text-red-700">
                {errors.total_budget_inr.message}
              </p>
            )}
          </div>

          <div>
            <label
              htmlFor="guest_count"
              className="mb-1 block text-xs font-semibold text-[#182235]"
            >
              Number of Guests <span className="text-red-700">*</span>
            </label>
            <input
              id="guest_count"
              type="number"
              min={1}
              step={1}
              aria-invalid={Boolean(errors.guest_count)}
              aria-describedby={errors.guest_count ? 'guest_count_err' : undefined}
              disabled={isRunning}
              className="triad-focus w-full rounded-lg border border-[#E5E8F0] bg-white px-3 py-2 text-sm text-[#182235] disabled:bg-[#F6F7FB]"
              {...register('guest_count')}
            />
            {errors.guest_count && (
              <p id="guest_count_err" role="alert" className="mt-1 text-xs text-red-700">
                {errors.guest_count.message}
              </p>
            )}
          </div>
        </div>

        <details
          open={optionalOpen || hasOptionalError}
          onToggle={(e) => setOptionalOpen(e.currentTarget.open)}
          className="rounded-lg border border-[#E5E8F0] bg-[#F6F7FB]/60 p-3"
        >
          <summary className="triad-focus cursor-pointer text-xs font-semibold text-[#17243A]">
            Optional Parameters (Duration, Start Time, Timezone, Venue Context)
          </summary>
          <div className="mt-3 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div>
              <label
                htmlFor="duration_hours"
                className="mb-1 block text-xs font-medium text-[#182235]"
              >
                Duration (Hours)
              </label>
              <input
                id="duration_hours"
                type="number"
                min={1}
                max={24}
                step={0.5}
                aria-invalid={Boolean(errors.duration_hours)}
                aria-describedby={errors.duration_hours ? 'duration_hours_err' : undefined}
                disabled={isRunning}
                className="triad-focus w-full rounded-lg border border-[#E5E8F0] bg-white px-3 py-1.5 text-sm text-[#182235]"
                {...register('duration_hours')}
              />
              {errors.duration_hours && (
                <p id="duration_hours_err" role="alert" className="mt-1 text-xs text-red-700">
                  {errors.duration_hours.message}
                </p>
              )}
            </div>

            <div>
              <label htmlFor="start_time" className="mb-1 block text-xs font-medium text-[#182235]">
                Start Time (24h)
              </label>
              <input
                id="start_time"
                type="time"
                aria-invalid={Boolean(errors.start_time)}
                aria-describedby={errors.start_time ? 'start_time_err' : undefined}
                disabled={isRunning}
                className="triad-focus w-full rounded-lg border border-[#E5E8F0] bg-white px-3 py-1.5 text-sm text-[#182235]"
                {...register('start_time')}
              />
              {errors.start_time && (
                <p id="start_time_err" role="alert" className="mt-1 text-xs text-red-700">
                  {errors.start_time.message}
                </p>
              )}
            </div>

            <div>
              <label htmlFor="timezone" className="mb-1 block text-xs font-medium text-[#182235]">
                Timezone
              </label>
              <select
                id="timezone"
                aria-invalid={Boolean(errors.timezone)}
                aria-describedby={errors.timezone ? 'timezone_err' : undefined}
                disabled={isRunning}
                className="triad-focus w-full rounded-lg border border-[#E5E8F0] bg-white px-3 py-1.5 text-sm text-[#182235]"
                {...register('timezone')}
              >
                <option value="Asia/Kolkata">Asia/Kolkata (IST)</option>
                <option value="UTC">UTC</option>
                <option value="America/New_York">America/New_York</option>
                <option value="Europe/London">Europe/London</option>
                <option value="Asia/Singapore">Asia/Singapore</option>
              </select>
              {errors.timezone && (
                <p id="timezone_err" role="alert" className="mt-1 text-xs text-red-700">
                  {errors.timezone.message}
                </p>
              )}
            </div>

            <div>
              <label
                htmlFor="venue_context"
                className="mb-1 block text-xs font-medium text-[#182235]"
              >
                Venue Context
              </label>
              <input
                id="venue_context"
                type="text"
                placeholder="e.g., Indoor hotel ballroom"
                aria-invalid={Boolean(errors.venue_context)}
                aria-describedby={errors.venue_context ? 'venue_context_err' : undefined}
                disabled={isRunning}
                className="triad-focus w-full rounded-lg border border-[#E5E8F0] bg-white px-3 py-1.5 text-sm text-[#182235]"
                {...register('venue_context')}
              />
              {errors.venue_context && (
                <p id="venue_context_err" role="alert" className="mt-1 text-xs text-red-700">
                  {errors.venue_context.message}
                </p>
              )}
            </div>
          </div>
        </details>

        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-[#E5E8F0] pt-4">
          <p className="max-w-xl text-xs text-[#6B7280]">
            Privacy notice: Event parameters are sent to the TRIAD backend and configured Gemini
            service to generate your plan. Do not enter personal guest details.
          </p>

          <div className="flex items-center gap-2">
            {isRunning && (
              <button
                type="button"
                onClick={onCancelRun}
                className="triad-focus inline-flex items-center gap-2 rounded-lg border border-[#E5E8F0] bg-white px-4 py-2 text-sm font-semibold text-[#182235] hover:bg-[#F6F7FB]"
              >
                <Square className="h-4 w-4 text-red-700" aria-hidden="true" />
                <span>Cancel Run</span>
              </button>
            )}
            <button
              type="submit"
              disabled={isRunning}
              className="triad-focus inline-flex items-center gap-2 rounded-lg bg-[#4F5FEA] px-5 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-[#3F4ED6] disabled:cursor-not-allowed disabled:opacity-55"
            >
              <Play className="h-4 w-4" aria-hidden="true" />
              <span>{isRunning ? 'Agents Running...' : 'Build My Event Plan'}</span>
            </button>
          </div>
        </div>
      </form>
    </section>
  );
};
