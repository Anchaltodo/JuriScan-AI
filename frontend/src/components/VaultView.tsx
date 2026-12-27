import { useEffect, useState } from 'react';
import { FilePlus2, FolderSearch, Search, Trash2, ArrowUpRight } from 'lucide-react';
import { api } from '../api';
import type { ContractDocument } from '../types';
import { RiskBadge, StatusBadge } from './RiskBadge';

export function VaultView({
  onOpenDocument,
  onNewAnalysis,
  notify,
}: {
  onOpenDocument: (id: string) => void;
  onNewAnalysis: () => void;
  notify: (type: 'success' | 'error', text: string) => void;
}) {
  const [docs, setDocs] = useState<ContractDocument[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [riskFilter, setRiskFilter] = useState('all');
  const [statusFilter, setStatusFilter] = useState('all');
  const [sortBy, setSortBy] = useState('created_at');

  const fetchDocs = async () => {
    setLoading(true);
    try {
      const res = await api.listDocuments({
        search,
        risk_level: riskFilter,
        status: statusFilter,
        sort_by: sortBy,
        sort_dir: sortBy === 'title' ? 'asc' : 'desc',
      });
      setDocs(res.documents);
    } catch (err) {
      notify('error', err instanceof Error ? err.message : 'Failed to load vault.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const timer = setTimeout(fetchDocs, 180);
    return () => clearTimeout(timer);
  }, [search, riskFilter, statusFilter, sortBy]);

  const handleDelete = async (e: React.MouseEvent, id: string, title: string) => {
    e.stopPropagation();
    try {
      await api.deleteDocument(id);
      setDocs((prev) => prev.filter((d) => d.id !== id));
      notify('success', `Deleted "${title}".`);
    } catch (err) {
      notify('error', err instanceof Error ? err.message : 'Delete failed.');
    }
  };

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.16em] text-tealbrand-700 mb-1">
            Repository
          </p>
          <h1 className="font-display text-3xl sm:text-4xl font-medium text-ink-900 tracking-tight">
            Contract Vault
          </h1>
          <p className="mt-1 text-sm text-ink-500">
            Search, filter, annotate, and export all analyzed agreements.
          </p>
        </div>
        <button
          type="button"
          onClick={onNewAnalysis}
          className="inline-flex items-center gap-2 rounded-xl bg-tealbrand-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-tealbrand-800 transition"
        >
          <FilePlus2 className="h-4 w-4" />
          New Analysis
        </button>
      </div>

      {/* Filters */}
      <div className="rounded-2xl border border-ivory-300 bg-white p-4 shadow-card grid md:grid-cols-12 gap-3">
        <div className="md:col-span-5 relative">
          <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-ink-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search titles, clauses, or text…"
            className="w-full rounded-xl border border-ivory-300 bg-ivory-50 pl-10 pr-3 py-2 text-sm outline-none focus:border-tealbrand-700 focus:bg-white"
          />
        </div>
        <select
          value={riskFilter}
          onChange={(e) => setRiskFilter(e.target.value)}
          className="md:col-span-2 rounded-xl border border-ivory-300 bg-ivory-50 px-3 py-2 text-sm outline-none focus:border-tealbrand-700"
        >
          <option value="all">All Risks</option>
          <option value="high">High Risk</option>
          <option value="medium">Medium Risk</option>
          <option value="low">Low Risk</option>
        </select>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="md:col-span-2 rounded-xl border border-ivory-300 bg-ivory-50 px-3 py-2 text-sm outline-none focus:border-tealbrand-700"
        >
          <option value="all">All Statuses</option>
          <option value="draft">Draft</option>
          <option value="reviewed">Reviewed</option>
          <option value="flagged">Flagged</option>
          <option value="approved">Approved</option>
          <option value="archived">Archived</option>
        </select>
        <select
          value={sortBy}
          onChange={(e) => setSortBy(e.target.value)}
          className="md:col-span-3 rounded-xl border border-ivory-300 bg-ivory-50 px-3 py-2 text-sm outline-none focus:border-tealbrand-700"
        >
          <option value="created_at">Sort: Newest First</option>
          <option value="risk_score">Sort: Highest Risk</option>
          <option value="title">Sort: Title (A–Z)</option>
          <option value="word_count">Sort: Word Count</option>
        </select>
      </div>

      {loading ? (
        <div className="space-y-3 animate-pulse">
          {[1, 2, 3].map((n) => (
            <div key={n} className="h-24 rounded-2xl bg-white border border-ivory-300" />
          ))}
        </div>
      ) : docs.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-ivory-300 bg-white py-14 px-6 text-center">
          <FolderSearch className="mx-auto h-9 w-9 text-ink-400 mb-3" />
          <p className="font-display text-xl text-ink-900 mb-1">No matching contracts found</p>
          <p className="text-xs text-ink-500">
            Adjust your filters or analyze a new contract to populate your vault.
          </p>
        </div>
      ) : (
        <div className="grid gap-3">
          {docs.map((doc) => (
            <div
              key={doc.id}
              onClick={() => onOpenDocument(doc.id)}
              className="group cursor-pointer rounded-2xl border border-ivory-300 bg-white p-5 shadow-card hover:border-tealbrand-700/40 hover:shadow-elevated transition flex flex-col md:flex-row md:items-center justify-between gap-4"
            >
              <div className="space-y-1.5 min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-2">
                  <h3 className="font-display text-xl font-medium text-ink-900 group-hover:text-tealbrand-800 transition truncate">
                    {doc.title}
                  </h3>
                  <StatusBadge status={doc.status} />
                </div>
                <p className="text-xs text-ink-500 line-clamp-1">{doc.summary}</p>
                <div className="flex flex-wrap items-center gap-3 text-[11px] text-ink-400 font-mono pt-0.5">
                  <span>{doc.document_type}</span>
                  <span>·</span>
                  <span>{doc.clauses.length} clauses</span>
                  <span>·</span>
                  <span>{doc.word_count.toLocaleString()} words</span>
                  <span>·</span>
                  <span>{new Date(doc.created_at).toLocaleDateString()}</span>
                </div>
              </div>
              <div className="flex items-center gap-3 shrink-0">
                <RiskBadge level={doc.risk_level} score={doc.risk_score} />
                <button
                  type="button"
                  onClick={(e) => handleDelete(e, doc.id, doc.title)}
                  aria-label={`Delete ${doc.title}`}
                  className="rounded-lg p-2 text-ink-400 hover:bg-red-50 hover:text-red-700 transition"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
                <ArrowUpRight className="h-4 w-4 text-ink-400 group-hover:text-tealbrand-700 transition" />
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
