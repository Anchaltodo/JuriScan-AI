import type { DocumentStatus, RiskLevel } from '../types';

export function RiskBadge({ level, score }: { level: RiskLevel; score?: number }) {
  const styles: Record<RiskLevel, string> = {
    low: 'bg-tealbrand-50 text-tealbrand-800 border-tealbrand-700/20',
    medium: 'bg-amber-50 text-amber-800 border-amber-600/25',
    high: 'bg-red-50 text-red-800 border-red-600/25',
  };
  const dot: Record<RiskLevel, string> = {
    low: 'bg-tealbrand-700',
    medium: 'bg-amber-600',
    high: 'bg-red-600',
  };

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-semibold capitalize tracking-tight ${styles[level]}`}
    >
      <span className={`h-1.5 w-1.5 rounded-full ${dot[level]}`} />
      {level}
      {typeof score === 'number' && <span className="font-mono text-[11px] opacity-85">· {score}</span>}
    </span>
  );
}

export function StatusBadge({ status }: { status: DocumentStatus }) {
  const map: Record<DocumentStatus, string> = {
    draft: 'bg-stone-100 text-stone-700 border-stone-200',
    reviewed: 'bg-sky-50 text-sky-800 border-sky-200',
    flagged: 'bg-red-50 text-red-800 border-red-200',
    approved: 'bg-emerald-50 text-emerald-800 border-emerald-200',
    archived: 'bg-zinc-100 text-zinc-600 border-zinc-200',
  };
  return (
    <span className={`inline-flex rounded-md border px-2 py-0.5 text-[11px] font-medium capitalize ${map[status]}`}>
      {status}
    </span>
  );
}

export function RiskGauge({ score, level }: { score: number; level: RiskLevel }) {
  const strokeColor = level === 'high' ? '#B91C1C' : level === 'medium' ? '#B45309' : '#0F5C5C';
  const radius = 38;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (Math.max(0, Math.min(100, score)) / 100) * circumference;

  return (
    <div className="relative flex h-24 w-24 items-center justify-center">
      <svg className="h-24 w-24 -rotate-90" viewBox="0 0 96 96">
        <circle cx="48" cy="48" r={radius} stroke="#E8E3D9" strokeWidth="8" fill="none" />
        <circle
          cx="48"
          cy="48"
          r={radius}
          stroke={strokeColor}
          strokeWidth="8"
          fill="none"
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          className="transition-all duration-700 ease-out"
        />
      </svg>
      <div className="absolute flex flex-col items-center">
        <span className="font-mono text-2xl font-semibold text-ink-900 leading-none">{score}</span>
        <span className="mt-0.5 text-[10px] font-medium uppercase tracking-wider text-ink-500">/100</span>
      </div>
    </div>
  );
}
