import { useMemo, useState } from 'react';
import type { HighlightSpan } from '../types';

const LABEL_CONFIG: Record<
  HighlightSpan['label'],
  { title: string; className: string; chip: string }
> = {
  PARTY: {
    title: 'Parties',
    className: 'bg-tealbrand-100 text-tealbrand-900 border-b-2 border-tealbrand-700/60',
    chip: 'bg-tealbrand-100 text-tealbrand-900 border-tealbrand-700/30',
  },
  DATE: {
    title: 'Dates',
    className: 'bg-sky-100 text-sky-950 border-b-2 border-sky-600/60',
    chip: 'bg-sky-100 text-sky-900 border-sky-500/30',
  },
  AMOUNT: {
    title: 'Amounts',
    className: 'bg-emerald-100 text-emerald-950 border-b-2 border-emerald-600/60',
    chip: 'bg-emerald-100 text-emerald-900 border-emerald-500/30',
  },
  CLAUSE: {
    title: 'Key Clauses',
    className: 'bg-amber-100/90 text-amber-950 border-b-2 border-amber-600/60',
    chip: 'bg-amber-100 text-amber-900 border-amber-500/30',
  },
};

export function HighlightedContract({ text, spans }: { text: string; spans: HighlightSpan[] }) {
  const [active, setActive] = useState<Record<HighlightSpan['label'], boolean>>({
    PARTY: true,
    DATE: true,
    AMOUNT: true,
    CLAUSE: true,
  });

  const segments = useMemo(() => {
    const visible = spans
      .filter((s) => active[s.label] && s.start >= 0 && s.end > s.start && s.end <= text.length)
      .sort((a, b) => a.start - b.start);

    const out: Array<{ text: string; span?: HighlightSpan }> = [];
    let cursor = 0;

    for (const span of visible) {
      if (span.start < cursor) continue;
      if (span.start > cursor) {
        out.push({ text: text.slice(cursor, span.start) });
      }
      out.push({ text: text.slice(span.start, span.end), span });
      cursor = span.end;
    }
    if (cursor < text.length) {
      out.push({ text: text.slice(cursor) });
    }
    return out;
  }, [text, spans, active]);

  const toggle = (label: HighlightSpan['label']) =>
    setActive((prev) => ({ ...prev, [label]: !prev[label] }));

  return (
    <div className="rounded-xl border border-ivory-300 bg-white overflow-hidden">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-ivory-300 bg-ivory-50 px-4 py-3">
        <span className="text-xs font-semibold uppercase tracking-wider text-ink-500">
          Annotated Document View
        </span>
        <div className="flex flex-wrap gap-1.5">
          {(Object.keys(LABEL_CONFIG) as Array<HighlightSpan['label']>).map((label) => {
            const cfg = LABEL_CONFIG[label];
            const count = spans.filter((s) => s.label === label).length;
            return (
              <button
                key={label}
                type="button"
                onClick={() => toggle(label)}
                className={`rounded-full border px-2.5 py-0.5 text-[11px] font-medium transition ${
                  active[label]
                    ? cfg.chip
                    : 'bg-white text-ink-400 border-ivory-300 line-through opacity-70'
                }`}
              >
                {cfg.title} ({count})
              </button>
            );
          })}
        </div>
      </div>

      <div className="max-h-[460px] overflow-y-auto p-5 text-[13.5px] leading-7 text-ink-900 whitespace-pre-wrap font-sans">
        {segments.map((seg, idx) =>
          seg.span ? (
            <mark
              key={idx}
              title={`${LABEL_CONFIG[seg.span.label].title} (${seg.span.source})`}
              className={`rounded-[3px] px-0.5 py-0.5 ${LABEL_CONFIG[seg.span.label].className}`}
            >
              {seg.text}
            </mark>
          ) : (
            <span key={idx}>{seg.text}</span>
          )
        )}
      </div>
    </div>
  );
}
