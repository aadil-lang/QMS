import { clsx } from 'clsx';

const statusConfig: Record<string, { bg: string; text: string }> = {
  SUBMITTED: { bg: 'bg-slate-500/10 border border-slate-500/20', text: 'text-slate-400' },
  AI_PROCESSING: { bg: 'bg-brand-500/10 border border-brand-500/20', text: 'text-brand-400' },
  NEEDS_HUMAN_REVIEW: { bg: 'bg-orange-500/10 border border-orange-500/20', text: 'text-orange-400' },
  UNDER_INVESTIGATION: { bg: 'bg-blue-500/10 border border-blue-500/20', text: 'text-blue-400' },
  CLOSED: { bg: 'bg-emerald-500/10 border border-emerald-500/20', text: 'text-emerald-400' },
};

const statusLabel: Record<string, string> = {
  SUBMITTED: 'Submitted',
  AI_PROCESSING: 'AI Processing',
  NEEDS_HUMAN_REVIEW: 'Needs Human Review',
  UNDER_INVESTIGATION: 'Under Investigation',
  CLOSED: 'Closed',
};

interface StatusChipProps {
  status: string;
}

export default function StatusChip({ status }: StatusChipProps) {
  // Normalize status string just in case
  const normalizedStatus = status?.toUpperCase() || 'SUBMITTED';
  const config = statusConfig[normalizedStatus] || { bg: 'bg-slate-700', text: 'text-slate-300' };
  
  return (
    <span className={clsx('inline-flex items-center text-[11px] font-semibold px-2.5 py-0.5 rounded-full whitespace-nowrap', config.bg, config.text)}>
      {statusLabel[normalizedStatus] || normalizedStatus.replace(/_/g, ' ')}
    </span>
  );
}
