import { clsx } from 'clsx';

type RiskLevel = 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL' | string;

const riskConfig: Record<string, { bg: string; text: string; dot: string }> = {
  LOW: { bg: 'bg-emerald-500/10 border-emerald-500/20', text: 'text-emerald-400', dot: 'bg-emerald-400' },
  MEDIUM: { bg: 'bg-amber-500/10 border-amber-500/20', text: 'text-amber-400', dot: 'bg-amber-400' },
  HIGH: { bg: 'bg-orange-500/10 border-orange-500/20', text: 'text-orange-400', dot: 'bg-orange-400' },
  CRITICAL: { bg: 'bg-red-500/10 border-red-500/20', text: 'text-red-400', dot: 'bg-red-400' },
};

interface RiskBadgeProps {
  level: RiskLevel;
  showDot?: boolean;
  size?: 'sm' | 'md' | 'lg';
}

export default function RiskBadge({ level, showDot = true, size = 'md' }: RiskBadgeProps) {
  const config = riskConfig[level?.toUpperCase()] || riskConfig['LOW'];
  const sizeClass = size === 'sm' ? 'text-[10px] px-2 py-0.5' : size === 'lg' ? 'text-sm px-3 py-1' : 'text-xs px-2.5 py-1';

  return (
    <span className={clsx('inline-flex items-center gap-1.5 rounded-full border font-semibold tracking-wide', config.bg, config.text, sizeClass)}>
      {showDot && <span className={clsx('w-1.5 h-1.5 rounded-full', config.dot)} />}
      {level?.toUpperCase() || 'N/A'}
    </span>
  );
}
