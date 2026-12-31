import { useEffect, useState } from 'react';
import { Activity, CheckCircle2, Cpu, ExternalLink, FileCode2, ScanText, Sparkles, XCircle } from 'lucide-react';
import { api } from '../api';
import type { HealthInfo } from '../types';

function StatusChip({ ok, label }: { ok: boolean; label: string }) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-semibold ${
        ok ? 'bg-tealbrand-50 text-tealbrand-800' : 'bg-amber-50 text-amber-800'
      }`}
    >
      {ok ? <CheckCircle2 className="h-3.5 w-3.5" /> : <XCircle className="h-3.5 w-3.5" />}
      {label}
    </span>
  );
}

export function SystemView() {
  const [health, setHealth] = useState<HealthInfo | null>(null);
  const [error, setError] = useState('');

  useEffect(() => {
    api
      .health()
      .then(setHealth)
      .catch((err) => setError(err instanceof Error ? err.message : 'Unable to reach API.'));
  }, []);

  const endpoints = [
    { method: 'GET', path: '/api/health', desc: 'Service, OCR, PDF, and NER model telemetry' },
    { method: 'POST', path: '/api/auth/register', desc: 'Create isolated analyst account & issue JWT' },
    { method: 'POST', path: '/api/auth/login', desc: 'Authenticate with PBKDF2-verified password' },
    { method: 'POST', path: '/api/documents/upload', desc: 'Upload PDF/TXT/MD and persist full analysis' },
    { method: 'POST', path: '/api/documents/analyze-text', desc: 'Analyze raw contract text with highlight spans' },
    { method: 'GET', path: '/api/documents', desc: 'Search, filter, and sort saved vault contracts' },
    { method: 'POST', path: '/api/documents/compare', desc: 'Side-by-side diff of entities, clauses & risk' },
    { method: 'GET', path: '/api/documents/{id}/ai/insights', desc: 'Load cached Gemini summary & Q&A history' },
    { method: 'POST', path: '/api/documents/{id}/ai/analyze', desc: 'On-demand Gemini summary & important clauses' },
    { method: 'POST', path: '/api/documents/{id}/ai/explain-clause', desc: 'Plain-English explanation of a contract clause' },
    { method: 'GET', path: '/api/documents/{id}/ai/risk-explanations', desc: 'Load cached Gemini risk breakdown explanations' },
    { method: 'POST', path: '/api/documents/{id}/ai/explain-risks', desc: 'On-demand Gemini explanation of triggered risk flags' },
    { method: 'POST', path: '/api/documents/{id}/ai/ask', desc: 'Contract-grounded Q&A with verified citations' },
    { method: 'GET', path: '/api/documents/{id}/export', desc: 'Download JSON, CSV, or Markdown report' },
    { method: 'GET', path: '/api/analytics/summary', desc: 'Portfolio KPIs, risk distribution & top clauses' },
    { method: 'POST', path: '/extract', desc: 'Backward-compatible form/file extraction endpoint' },
  ];

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.16em] text-tealbrand-700 mb-1">
            Platform Telemetry
          </p>
          <h1 className="font-display text-3xl sm:text-4xl font-medium text-ink-900 tracking-tight">
            System &amp; API Reference
          </h1>
          <p className="mt-1 text-sm text-ink-500">
            Live backend engine diagnostics and REST endpoint overview.
          </p>
        </div>
        <a
          href="/docs"
          target="_blank"
          rel="noreferrer"
          className="inline-flex items-center gap-2 rounded-xl border border-ivory-300 bg-white px-4 py-2.5 text-sm font-semibold text-ink-900 hover:bg-ivory-200/60 transition"
        >
          Open Swagger UI
          <ExternalLink className="h-4 w-4" />
        </a>
      </div>

      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
          {error}
        </div>
      )}

      <div className="grid md:grid-cols-2 xl:grid-cols-4 gap-4">
        <div className="rounded-2xl border border-ivory-300 bg-white p-5 shadow-card space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-ink-500">
              API Server
            </span>
            <Activity className="h-4 w-4 text-tealbrand-700" />
          </div>
          <p className="font-display text-2xl text-ink-900">
            {health ? `${health.app} v${health.version}` : 'Loading…'}
          </p>
          <StatusChip ok={Boolean(health)} label={health?.status === 'healthy' ? 'Healthy' : 'Offline'} />
          <p className="text-xs text-ink-500 font-mono">
            env: {health?.environment ?? '—'} · max upload: {health?.max_upload_mb ?? '—'} MB
          </p>
        </div>

        <div className="rounded-2xl border border-ivory-300 bg-white p-5 shadow-card space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-ink-500">
              PDF &amp; OCR Engine
            </span>
            <ScanText className="h-4 w-4 text-tealbrand-700" />
          </div>
          <p className="font-display text-2xl text-ink-900">
            {health?.ocr.ocr_available ? 'OCR + Digital' : 'Digital PDF Mode'}
          </p>
          <StatusChip
            ok={Boolean(health?.ocr.pdfplumber_available || health?.ocr.pypdf_available)}
            label={
              health?.ocr.pdfplumber_available
                ? 'pdfplumber ready'
                : health?.ocr.pypdf_available
                ? 'pypdf ready'
                : 'No PDF parser'
            }
          />
          <p className="text-xs text-ink-500">
            {health?.ocr.tesseract_binary
              ? `Tesseract: ${health.ocr.tesseract_binary}`
              : 'Tesseract binary not detected on this host (available automatically in Docker).'}
          </p>
        </div>

        <div className="rounded-2xl border border-ivory-300 bg-white p-5 shadow-card space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-ink-500">
              NLP / NER Engine
            </span>
            <Cpu className="h-4 w-4 text-tealbrand-700" />
          </div>
          <p className="font-display text-2xl text-ink-900">
            {health?.nlp.model_loaded ? 'spaCy + Rules' : 'Hybrid Rules'}
          </p>
          <StatusChip
            ok={Boolean(health?.nlp.model_loaded)}
            label={health?.nlp.model_loaded ? 'NER Model Loaded' : 'Regex + Risk Fallback'}
          />
          <p className="text-xs text-ink-500 font-mono">
            labels: {(health?.nlp.model_labels ?? []).join(', ') || 'DATE, PARTY, TERMINATION'}
          </p>
        </div>

        <div className="rounded-2xl border border-ivory-300 bg-white p-5 shadow-card space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-ink-500">
              Gemini AI Engine
            </span>
            <Sparkles className="h-4 w-4 text-tealbrand-700" />
          </div>
          <p className="font-display text-2xl text-ink-900">
            {health?.ai?.available ? 'Gemini Ready' : 'Not Configured'}
          </p>
          <StatusChip
            ok={Boolean(health?.ai?.available)}
            label={
              health?.ai?.available
                ? 'On-Demand Active'
                : health?.ai?.configured
                ? 'SDK Missing'
                : 'API Key Unset'
            }
          />
          <p className="text-xs text-ink-500 font-mono">
            model: {health?.ai?.model ?? 'gemini-helium'} · store: false
          </p>
        </div>
      </div>

      <div className="rounded-2xl border border-ivory-300 bg-white shadow-card overflow-hidden">
        <div className="flex items-center gap-2 px-6 py-4 border-b border-ivory-300">
          <FileCode2 className="h-4 w-4 text-tealbrand-700" />
          <h3 className="font-display text-xl font-medium text-ink-900">REST API Endpoints</h3>
        </div>
        <div className="divide-y divide-ivory-200">
          {endpoints.map((ep) => (
            <div
              key={`${ep.method}-${ep.path}`}
              className="flex flex-col sm:flex-row sm:items-center gap-2 sm:gap-4 px-6 py-3.5 text-sm"
            >
              <span
                className={`w-16 shrink-0 text-center rounded-md px-2 py-0.5 font-mono text-[11px] font-semibold ${
                  ep.method === 'GET'
                    ? 'bg-tealbrand-50 text-tealbrand-800'
                    : 'bg-amber-50 text-amber-800'
                }`}
              >
                {ep.method}
              </span>
              <code className="font-mono text-xs text-ink-900 sm:w-64 shrink-0">{ep.path}</code>
              <span className="text-xs text-ink-500">{ep.desc}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
