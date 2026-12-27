import { useState } from 'react';
import {
  ArrowLeft,
  Calendar,
  Coins,
  Download,
  FileText,
  Gavel,
  Save,
  ShieldAlert,
  Trash2,
  Users,
} from 'lucide-react';
import { api } from '../api';
import type { ContractDocument, DocumentStatus } from '../types';
import { HighlightedContract } from './HighlightedContract';
import { RiskBadge, RiskGauge, StatusBadge } from './RiskBadge';

export function DocumentDetailView({
  document: doc,
  onBack,
  onUpdated,
  onDeleted,
  notify,
}: {
  document: ContractDocument;
  onBack: () => void;
  onUpdated: (doc: ContractDocument) => void;
  onDeleted: (id: string) => void;
  notify: (type: 'success' | 'error', text: string) => void;
}) {
  const [status, setStatus] = useState<DocumentStatus>(doc.status);
  const [notes, setNotes] = useState(doc.notes);
  const [saving, setSaving] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [activeTab, setActiveTab] = useState<'overview' | 'clauses' | 'text'>('overview');

  const handleSave = async () => {
    setSaving(true);
    try {
      const res = await api.updateDocument(doc.id, { status, notes });
      onUpdated(res.document);
      notify('success', 'Review status and notes saved.');
    } catch (err) {
      notify('error', err instanceof Error ? err.message : 'Failed to save changes.');
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async () => {
    try {
      await api.deleteDocument(doc.id);
      notify('success', 'Contract removed from your vault.');
      onDeleted(doc.id);
    } catch (err) {
      notify('error', err instanceof Error ? err.message : 'Could not delete contract.');
    }
  };

  const handleExport = async (fmt: 'json' | 'csv' | 'md') => {
    try {
      await api.downloadExport(doc.id, doc.title, fmt);
      notify('success', `Exported ${fmt.toUpperCase()} report.`);
    } catch (err) {
      notify('error', err instanceof Error ? err.message : 'Export failed.');
    }
  };

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Top Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <button
          type="button"
          onClick={onBack}
          className="inline-flex items-center gap-1.5 text-sm font-semibold text-ink-500 hover:text-ink-900 transition"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to Vault
        </button>

        <div className="flex flex-wrap items-center gap-2">
          {(['json', 'csv', 'md'] as const).map((fmt) => (
            <button
              key={fmt}
              type="button"
              onClick={() => handleExport(fmt)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-ivory-300 bg-white px-3 py-1.5 text-xs font-semibold uppercase tracking-wider text-ink-700 hover:bg-ivory-200/60 transition"
            >
              <Download className="h-3.5 w-3.5" />
              {fmt}
            </button>
          ))}
          {!confirmDelete ? (
            <button
              type="button"
              onClick={() => setConfirmDelete(true)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-red-200 bg-white px-3 py-1.5 text-xs font-semibold text-red-700 hover:bg-red-50 transition"
            >
              <Trash2 className="h-3.5 w-3.5" />
              Delete
            </button>
          ) : (
            <div className="inline-flex items-center gap-1.5 rounded-lg border border-red-300 bg-red-50 px-2.5 py-1 text-xs">
              <span className="font-medium text-red-900">Confirm?</span>
              <button
                type="button"
                onClick={handleDelete}
                className="rounded bg-red-700 px-2 py-0.5 font-semibold text-white hover:bg-red-800"
              >
                Delete
              </button>
              <button
                type="button"
                onClick={() => setConfirmDelete(false)}
                className="px-1 text-ink-600 hover:underline"
              >
                Cancel
              </button>
            </div>
          )}
        </div>
      </div>

      {/* Hero Summary Card */}
      <div className="rounded-2xl border border-ivory-300 bg-white p-6 shadow-card">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div className="space-y-2.5 flex-1">
            <div className="flex flex-wrap items-center gap-2">
              <span className="rounded-full bg-ivory-200 px-2.5 py-0.5 text-[11px] font-semibold text-ink-700">
                {doc.document_type}
              </span>
              <StatusBadge status={doc.status} />
              <span className="font-mono text-[11px] text-ink-400">
                {doc.word_count.toLocaleString()} words · {doc.page_count} page{doc.page_count > 1 ? 's' : ''} · {doc.extraction_method}
              </span>
            </div>
            <h1 className="font-display text-3xl font-medium text-ink-900">{doc.title}</h1>
            <p className="text-sm leading-relaxed text-ink-600">{doc.summary}</p>
          </div>
          <div className="flex items-center gap-4 shrink-0 rounded-2xl bg-ivory-50 border border-ivory-300 p-4">
            <RiskGauge score={doc.risk_score} level={doc.risk_level} />
            <div>
              <p className="text-[11px] uppercase tracking-wider font-semibold text-ink-500">
                Risk Rating
              </p>
              <div className="mt-1">
                <RiskBadge level={doc.risk_level} />
              </div>
              <p className="mt-1.5 text-xs text-ink-500">
                {doc.risk_flags.length} flag{doc.risk_flags.length === 1 ? '' : 's'} triggered
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* Inner Tabs */}
      <div className="flex gap-2 border-b border-ivory-300">
        {[
          { id: 'overview', label: 'Entities & Risk Flags' },
          { id: 'clauses', label: `Clauses (${doc.clauses.length})` },
          { id: 'text', label: 'Annotated Document' },
        ].map((tab) => (
          <button
            key={tab.id}
            type="button"
            onClick={() => setActiveTab(tab.id as typeof activeTab)}
            className={`px-4 py-2.5 text-sm font-semibold border-b-2 transition -mb-[1px] ${
              activeTab === tab.id
                ? 'border-tealbrand-700 text-tealbrand-800'
                : 'border-transparent text-ink-500 hover:text-ink-900'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {activeTab === 'overview' && (
        <div className="grid lg:grid-cols-12 gap-5">
          {/* Left: Entities + Risk Flags */}
          <div className="lg:col-span-8 space-y-5">
            <div className="grid sm:grid-cols-2 gap-4">
              {[
                {
                  label: 'Parties Identified',
                  icon: Users,
                  items: doc.entities.parties?.list ?? [],
                  empty: 'No named parties detected',
                },
                {
                  label: 'Key Dates',
                  icon: Calendar,
                  items: doc.entities.dates ?? [],
                  empty: 'No dates detected',
                },
                {
                  label: 'Monetary Values',
                  icon: Coins,
                  items: doc.entities.amounts ?? [],
                  empty: 'No monetary values detected',
                },
                {
                  label: 'Governing Law & Notice',
                  icon: Gavel,
                  items: [
                    ...(doc.entities.governing_law ?? []),
                    ...(doc.entities.notice_periods ?? []),
                  ],
                  empty: 'Not explicitly specified',
                },
              ].map((card) => (
                <div
                  key={card.label}
                  className="rounded-2xl border border-ivory-300 bg-white p-5 shadow-card"
                >
                  <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-ink-500 mb-3">
                    <card.icon className="h-4 w-4 text-tealbrand-700" />
                    {card.label}
                  </div>
                  {card.items.length > 0 ? (
                    <div className="flex flex-wrap gap-1.5">
                      {card.items.map((item, idx) => (
                        <span
                          key={idx}
                          className="rounded-lg bg-ivory-100 border border-ivory-300 px-2.5 py-1 text-xs font-medium text-ink-900"
                        >
                          {item}
                        </span>
                      ))}
                    </div>
                  ) : (
                    <p className="text-xs italic text-ink-400">{card.empty}</p>
                  )}
                </div>
              ))}
            </div>

            <div className="rounded-2xl border border-ivory-300 bg-white p-6 shadow-card">
              <div className="flex items-center gap-2 mb-4">
                <ShieldAlert className="h-5 w-5 text-red-700" />
                <h3 className="font-display text-xl font-medium text-ink-900">
                  Explainable Risk Breakdown
                </h3>
              </div>
              {doc.risk_flags.length === 0 ? (
                <p className="text-sm text-ink-500">
                  No major risk indicators triggered during review.
                </p>
              ) : (
                <div className="space-y-3">
                  {doc.risk_flags.map((flag) => (
                    <div
                      key={flag.code}
                      className="flex items-start justify-between gap-4 rounded-xl border border-ivory-300 bg-ivory-50/70 p-4"
                    >
                      <div>
                        <div className="flex items-center gap-2 mb-1">
                          <RiskBadge level={flag.severity} />
                          <span className="text-sm font-semibold text-ink-900">{flag.title}</span>
                        </div>
                        <p className="text-xs leading-relaxed text-ink-600">{flag.detail}</p>
                      </div>
                      <span className="shrink-0 font-mono text-xs font-semibold text-ink-700 bg-white border border-ivory-300 rounded-md px-2 py-1">
                        +{flag.points} pts
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* Right: Reviewer Workflow Panel */}
          <div className="lg:col-span-4 space-y-4">
            <div className="rounded-2xl border border-ivory-300 bg-white p-5 shadow-card space-y-4">
              <h3 className="font-display text-xl font-medium text-ink-900">Reviewer Workflow</h3>
              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-ink-500 mb-1.5">
                  Review Status
                </label>
                <select
                  value={status}
                  onChange={(e) => setStatus(e.target.value as DocumentStatus)}
                  className="w-full rounded-xl border border-ivory-300 bg-ivory-50 px-3 py-2.5 text-sm text-ink-900 outline-none focus:border-tealbrand-700"
                >
                  <option value="draft">Draft</option>
                  <option value="reviewed">Reviewed</option>
                  <option value="flagged">Flagged</option>
                  <option value="approved">Approved</option>
                  <option value="archived">Archived</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-ink-500 mb-1.5">
                  Counsel Notes
                </label>
                <textarea
                  rows={6}
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  placeholder="Record negotiation points, redlines, or follow-up items..."
                  className="w-full rounded-xl border border-ivory-300 bg-ivory-50 p-3 text-sm text-ink-900 outline-none focus:border-tealbrand-700"
                />
              </div>
              <button
                type="button"
                disabled={saving}
                onClick={handleSave}
                className="w-full inline-flex items-center justify-center gap-2 rounded-xl bg-tealbrand-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-tealbrand-800 disabled:opacity-60 transition"
              >
                <Save className="h-4 w-4" />
                {saving ? 'Saving…' : 'Save Review Notes'}
              </button>
            </div>
          </div>
        </div>
      )}

      {activeTab === 'clauses' && (
        <div className="space-y-3">
          {doc.clauses.length === 0 ? (
            <div className="rounded-2xl border border-ivory-300 bg-white p-10 text-center text-sm text-ink-500">
              No specialized legal clauses matched this document.
            </div>
          ) : (
            doc.clauses.map((clause, idx) => (
              <div
                key={idx}
                className="rounded-2xl border border-ivory-300 bg-white p-5 shadow-card space-y-2"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <FileText className="h-4 w-4 text-tealbrand-700" />
                    <span className="font-semibold text-sm text-ink-900">{clause.label}</span>
                  </div>
                  <RiskBadge level={clause.severity} />
                </div>
                <p className="text-sm leading-relaxed text-ink-700">{clause.text}</p>
                <div className="flex flex-wrap gap-1.5 pt-1">
                  {clause.matched_keywords.map((kw) => (
                    <span
                      key={kw}
                      className="rounded bg-ivory-100 px-2 py-0.5 font-mono text-[10px] text-ink-500"
                    >
                      match: {kw}
                    </span>
                  ))}
                </div>
              </div>
            ))
          )}
        </div>
      )}

      {activeTab === 'text' && (
        <HighlightedContract text={doc.raw_text || ''} spans={doc.spans || []} />
      )}
    </div>
  );
}
