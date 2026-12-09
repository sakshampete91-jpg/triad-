import { zodResolver } from '@hookform/resolvers/zod';
import { Play, Square } from 'lucide-react';
import React, { useState } from 'react';
import { useForm, type Resolver } from 'react-hook-form';
import { FormField } from '../../components/common/FormField';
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

const INPUT_CLASS =
  'triad-focus w-full rounded-lg border border-[#E5E8F0] bg-white px-3 py-2 text-sm text-[#182235] disabled:bg-[#F6F7FB]';
const COMPACT_INPUT_CLASS =
  'triad-focus w-full rounded-lg border border-[#E5E8F0] bg-white px-3 py-1.5 text-sm text-[#182235] disabled:bg-[#F6F7FB]';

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
        <p className="mt-0.5 text-xs text-[#4B5563]">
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
          <FormField
            id="event_type"
            label="Event Type"
            required
            errorMessage={errors.event_type?.message}
          >
            {(a11yProps) => (
              <input
                {...a11yProps}
                type="text"
                placeholder="e.g., Tech Conference, Wedding Reception"
                disabled={isRunning}
                className={INPUT_CLASS}
                {...register('event_type')}
              />
            )}
          </FormField>

          <FormField
            id="event_date"
            label="Event Date"
            required
            errorMessage={errors.event_date?.message}
          >
            {(a11yProps) => (
              <input
                {...a11yProps}
                type="date"
                min={getTodayIsoDate()}
                disabled={isRunning}
                className={INPUT_CLASS}
                {...register('event_date')}
              />
            )}
          </FormField>

          <FormField
            id="total_budget_inr"
            label="Total Budget (INR)"
            required
            errorMessage={errors.total_budget_inr?.message}
          >
            {(a11yProps) => (
              <input
                {...a11yProps}
                type="number"
                min={1000}
                step={100}
                disabled={isRunning}
                className={INPUT_CLASS}
                {...register('total_budget_inr')}
              />
            )}
          </FormField>

          <FormField
            id="guest_count"
            label="Number of Guests"
            required
            errorMessage={errors.guest_count?.message}
          >
            {(a11yProps) => (
              <input
                {...a11yProps}
                type="number"
                min={1}
                step={1}
                disabled={isRunning}
                className={INPUT_CLASS}
                {...register('guest_count')}
              />
            )}
          </FormField>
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
            <FormField
              id="duration_hours"
              label="Duration (Hours)"
              errorMessage={errors.duration_hours?.message}
            >
              {(a11yProps) => (
                <input
                  {...a11yProps}
                  type="number"
                  min={1}
                  max={24}
                  step={0.5}
                  disabled={isRunning}
                  className={COMPACT_INPUT_CLASS}
                  {...register('duration_hours')}
                />
              )}
            </FormField>

            <FormField
              id="start_time"
              label="Start Time (24h)"
              errorMessage={errors.start_time?.message}
            >
              {(a11yProps) => (
                <input
                  {...a11yProps}
                  type="time"
                  disabled={isRunning}
                  className={COMPACT_INPUT_CLASS}
                  {...register('start_time')}
                />
              )}
            </FormField>

            <FormField id="timezone" label="Timezone" errorMessage={errors.timezone?.message}>
              {(a11yProps) => (
                <select
                  {...a11yProps}
                  disabled={isRunning}
                  className={COMPACT_INPUT_CLASS}
                  {...register('timezone')}
                >
                  <option value="Asia/Kolkata">Asia/Kolkata (IST)</option>
                  <option value="UTC">UTC</option>
                  <option value="America/New_York">America/New_York</option>
                  <option value="Europe/London">Europe/London</option>
                  <option value="Asia/Singapore">Asia/Singapore</option>
                </select>
              )}
            </FormField>

            <FormField
              id="venue_context"
              label="Venue Context"
              errorMessage={errors.venue_context?.message}
            >
              {(a11yProps) => (
                <input
                  {...a11yProps}
                  type="text"
                  placeholder="e.g., Indoor hotel ballroom"
                  disabled={isRunning}
                  className={COMPACT_INPUT_CLASS}
                  {...register('venue_context')}
                />
              )}
            </FormField>
          </div>
        </details>

        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-[#E5E8F0] pt-4">
          <p className="max-w-xl text-xs text-[#4B5563]">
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
