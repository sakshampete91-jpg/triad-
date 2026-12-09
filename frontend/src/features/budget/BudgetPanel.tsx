import React from 'react';
import type { BudgetSummary } from '../../types/planning';
import { formatInr } from '../../utils/formatters';

interface BudgetPanelProps {
  budget: BudgetSummary;
}

export const BudgetPanel: React.FC<BudgetPanelProps> = ({ budget }) => {
  return (
    <div className="space-y-4">
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-4">
        <div className="rounded-lg border border-[#E5E8F0] bg-[#F6F7FB]/60 p-3">
          <p className="text-xs text-[#4B5563]">Allocated Total</p>
          <p className="mt-0.5 text-base font-bold text-[#17243A]">
            {formatInr(budget.total_allocated_inr)}
          </p>
        </div>
        <div className="rounded-lg border border-[#E5E8F0] bg-[#F6F7FB]/60 p-3">
          <p className="text-xs text-[#4B5563]">Remaining Unallocated</p>
          <p className="mt-0.5 text-base font-bold text-[#136F5C]">
            {formatInr(budget.remaining_inr)}
          </p>
        </div>
        <div className="rounded-lg border border-[#E5E8F0] bg-[#F6F7FB]/60 p-3">
          <p className="text-xs text-[#4B5563]">Contingency Reserve</p>
          <p className="mt-0.5 text-base font-bold text-[#17243A]">
            {formatInr(budget.contingency_inr)}
          </p>
        </div>
        <div className="rounded-lg border border-[#E5E8F0] bg-[#F6F7FB]/60 p-3">
          <p className="text-xs text-[#4B5563]">Cost Per Guest</p>
          <p className="mt-0.5 text-base font-bold text-[#17243A]">
            {formatInr(budget.cost_per_guest_inr)}
          </p>
        </div>
      </div>

      <div className="overflow-x-auto rounded-lg border border-[#E5E8F0]">
        <table className="w-full border-collapse text-left text-sm">
          <caption className="sr-only">
            Deterministic event budget breakdown showing category priority, allocation weight, share
            percentage, calculated INR amount, and rationale
          </caption>
          <thead>
            <tr className="border-b border-[#E5E8F0] bg-[#F6F7FB] text-xs font-semibold text-[#17243A]">
              <th scope="col" className="px-3.5 py-2.5">
                Category
              </th>
              <th scope="col" className="px-3.5 py-2.5">
                Priority
              </th>
              <th scope="col" className="px-3.5 py-2.5">
                Weight
              </th>
              <th scope="col" className="px-3.5 py-2.5">
                Share
              </th>
              <th scope="col" className="px-3.5 py-2.5">
                Calculated Amount
              </th>
              <th scope="col" className="px-3.5 py-2.5">
                Rationale
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#E5E8F0] bg-white">
            {budget.categories.map((cat) => (
              <tr key={cat.category}>
                <td className="px-3.5 py-3 font-medium text-[#17243A]">
                  <span>{cat.category}</span>
                  {cat.is_contingency && (
                    <span className="ml-2 rounded bg-[#ECEEFF] px-1.5 py-0.5 text-[10px] font-semibold text-[#3340B8]">
                      Reserve
                    </span>
                  )}
                </td>
                <td className="px-3.5 py-3 text-xs">
                  <span
                    className={`rounded-full px-2 py-0.5 font-semibold ${
                      cat.essential
                        ? 'bg-[#21A68A]/15 text-[#136F5C]'
                        : 'bg-[#F6F7FB] text-[#374151]'
                    }`}
                  >
                    {cat.essential ? 'Essential' : 'Optional'}
                  </span>
                </td>
                <td className="px-3.5 py-3 font-mono text-xs text-[#4B5563]">
                  {cat.allocation_weight}
                </td>
                <td className="px-3.5 py-3 text-xs font-semibold text-[#182235]">
                  {cat.percentage.toFixed(2)}%
                </td>
                <td className="px-3.5 py-3 font-mono text-xs font-semibold text-[#17243A]">
                  {formatInr(cat.amount_inr)}
                </td>
                <td className="px-3.5 py-3 text-xs text-[#4B5563]">{cat.reason}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
