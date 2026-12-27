import { useEffect, useState } from 'react';
import { GitCompareArrows, Loader2 } from 'lucide-react';
import { api } from '../api';
import type { CompareResult, ContractDocument, DiffGroup } from '../types';
import { RiskBadge } from './RiskBadge';

function DiffSection({
  title,
  group,
  labelA,
  labelB,
}: {
  title: string;
  group: DiffGroup;
  labelA: string;
  labelB: string;
}) {
  return (
    <div className="rounded-2xl border border-ivory-300 bg-white p-5 shadow-card">
      <h4 className="font-display text-lg font-medium text-ink-900 mb-3">{title}</h4>
      <div className="grid md:grid-cols-3 gap-3 text-xs">
        <div className="rounded-xl bg-amber-50/60 border border-amber-200/70 p-3">
          <p className="font-semibold text-amber-900 mb-2 truncate">Only in {labelA}</p>
          {group.only_a.length ? (
            <ul className="space-y-1 text-ink-800">
              {group.only_a.map((item) => (
                <li key={item}>• {item}</li>
              ))}
            </ul>
          ) : (
            <p className="italic text-ink-400">None</p>
          )}
        </div>
        <div className="rounded-xl bg-tealbrand-50/70 border border-tealbrand-700/20 p-3">
          <p className="font-semibold text-tealbrand-900 mb-2">Shared in Both</p>
          {group.shared.length ? (
            <ul className="space-y-1 text-ink-800">
              {group.shared.map((item) => (
                <li key={item}>• {item}</li>
              ))}
            </ul>
          ) : (
            <p className="italic text-ink-400">None</p>
          )}
        </div>
        <div className="rounded-xl bg-sky-50/60 border border-sky-200/70 p-3">
          <p className="font-semibold text-sky-900 mb-2 truncate">Only in {labelB}</p>
          {group.only_b.length ? (
            <ul className="space-y-1 text-ink-800">
              {group.only_b.map((item) => (
                <li key={item}>• {item}</li>
              ))}
            </ul>
          ) : (
            <p className="italic text-ink-400">None</p>
          )}
        </div>
      </div>
    </div>
  );
}

export function CompareView({
  notify,
}: {
  notify: (type: 'success' | 'error', text: string) => void;
}) {
  const [docs, setDocs] = useState<ContractDocument[]>([]);
  const [idA, setIdA] = useState('');
  const [idB, setIdB] = useState('');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<CompareResult | null>(null);

  useEffect(() => {
    api
      .listDocuments({ sort_by: 'created_at', sort_dir: 'desc' })
      .then((res) => {
        setDocs(res.documents);
        if (res.documents.length >= 2) {
          setIdA(res.documents[0].id);
          setIdB(res.documents[1].id);
        }
      })
      .catch(() => {});
  }, []);

  const handleCompare = async () => {
    if (!idA || !idB || idA === idB) {
      notify('error', 'Select two distinct contracts to compare.');
      return;
    }
    setLoading(true);
    try {
      const res = await api.compareDocuments(idA, idB);
      setResult(res);
    } catch (err) {
      notify('error', err instanceof Error ? err.message : 'Comparison failed.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6 animate-fade-in">
      <div>
        <p className="text-xs font-semibold uppercase tracking-[0.16em] text-tealbrand-700 mb-1">
          Diff Workbench
        </p>
        <h1 className="font-display text-3xl sm:text-4xl font-medium text-ink-900 tracking-tight">
          Compare Contracts
        </h1>
        <p className="mt-1 text-sm text-ink-500">
          Contrast parties, monetary terms, clause coverage, and risk exposure side by side.
        </p>
      </div>

      {docs.length < 2 ? (
        <div className="rounded-2xl border border-dashed border-ivory-300 bg-white p-12 text-center">
          <GitCompareArrows className="mx-auto h-9 w-9 text-ink-400 mb-3" />
          <p className="font-display text-xl text-ink-900 mb-1">
            Analyze at least two contracts first
          </p>
          <p className="text-xs text-ink-500">
            Once two or more documents exist in your vault, you can diff them here.
          </p>
        </div>
      ) : (
        <>
          <div className="rounded-2xl border border-ivory-300 bg-white p-5 shadow-card grid md:grid-cols-12 gap-4 items-end">
            <div className="md:col-span-5">
              <label className="block text-xs font-semibold uppercase tracking-wider text-ink-500 mb-1.5">
                Contract A (Baseline)
              </label>
              <select
                value={idA}
                onChange={(e) => setIdA(e.target.value)}
                className="w-full rounded-xl border border-ivory-300 bg-ivory-50 px-3 py-2.5 text-sm outline-none focus:border-tealbrand-700"
              >
                {docs.map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.title} ({d.risk_score}/100)
                  </option>
                ))}
              </select>
            </div>
            <div className="md:col-span-5">
              <label className="block text-xs font-semibold uppercase tracking-wider text-ink-500 mb-1.5">
                Contract B (Comparison)
              </label>
              <select
                value={idB}
                onChange={(e) => setIdB(e.target.value)}
                className="w-full rounded-xl border border-ivory-300 bg-ivory-50 px-3 py-2.5 text-sm outline-none focus:border-tealbrand-700"
              >
                {docs.map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.title} ({d.risk_score}/100)
                  </option>
                ))}
              </select>
            </div>
            <div className="md:col-span-2">
              <button
                type="button"
                disabled={loading}
                onClick={handleCompare}
                className="w-full inline-flex items-center justify-center gap-2 rounded-xl bg-tealbrand-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-tealbrand-800 disabled:opacity-60 transition"
              >
                {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <GitCompareArrows className="h-4 w-4" />}
                Diff
              </button>
            </div>
          </div>

          {result && (
            <div className="space-y-4 animate-slide-up">
              <div className="rounded-2xl bg-ink-900 text-white p-6 flex flex-col md:flex-row md:items-center justify-between gap-4">
                <div>
                  <p className="text-[11px] uppercase tracking-wider text-teal-300 font-semibold mb-1">
                    Comparison Verdict
                  </p>
                  <p className="font-display text-2xl">{result.verdict}</p>
                </div>
                <div className="flex items-center gap-3 shrink-0">
                  <div className="text-center rounded-xl bg-white/10 px-4 py-2">
                    <p className="text-[10px] uppercase tracking-wider text-ivory-300/75 truncate max-w-[110px]">
                      {result.document_a.title}
                    </p>
                    <div className="mt-1">
                      <RiskBadge level={result.document_a.risk_level} score={result.document_a.risk_score} />
                    </div>
                  </div>
                  <span className="font-mono text-sm text-ivory-300">vs</span>
                  <div className="text-center rounded-xl bg-white/10 px-4 py-2">
                    <p className="text-[10px] uppercase tracking-wider text-ivory-300/75 truncate max-w-[110px]">
                      {result.document_b.title}
                    </p>
                    <div className="mt-1">
                      <RiskBadge level={result.document_b.risk_level} score={result.document_b.risk_score} />
                    </div>
                  </div>
                </div>
              </div>

              <DiffSection
                title="Risk Flags"
                group={result.diff.risk_flags}
                labelA={result.document_a.title}
                labelB={result.document_b.title}
              />
              <DiffSection
                title="Clause Coverage"
                group={result.diff.clauses}
                labelA={result.document_a.title}
                labelB={result.document_b.title}
              />
              <DiffSection
                title="Parties & Organizations"
                group={result.diff.parties}
                labelA={result.document_a.title}
                labelB={result.document_b.title}
              />
              <DiffSection
                title="Monetary Values"
                group={result.diff.amounts}
                labelA={result.document_a.title}
                labelB={result.document_b.title}
              />
            </div>
          )}
        </>
      )}
    </div>
  );
}
