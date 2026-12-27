import { useEffect, useRef, useState } from 'react';
import {
  FileText,
  Loader2,
  Sparkles,
  Upload,
  CheckCircle2,
  AlertCircle,
} from 'lucide-react';
import { api } from '../api';
import type { ContractDocument, SampleCatalogItem } from '../types';

export function AnalyzerView({
  onAnalyzed,
  notify,
}: {
  onAnalyzed: (doc: ContractDocument) => void;
  notify: (type: 'success' | 'error', text: string) => void;
}) {
  const [inputMode, setInputMode] = useState<'upload' | 'text'>('upload');
  const [title, setTitle] = useState('');
  const [text, setText] = useState('');
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [dragActive, setDragActive] = useState(false);
  const [loading, setLoading] = useState(false);
  const [stepIdx, setStepIdx] = useState(0);
  const [samples, setSamples] = useState<SampleCatalogItem[]>([]);
  const [error, setError] = useState('');
  const fileInputRef = useRef<HTMLInputElement>(null);

  const pipelineSteps = [
    'Extracting & normalizing contract text',
    'Running entity extraction (parties, dates, amounts)',
    'Classifying clauses across 10 legal categories',
    'Scoring risk exposure & building highlight spans',
  ];

  useEffect(() => {
    api
      .samples()
      .then((res) => setSamples(res.samples))
      .catch(() => {});
  }, []);

  useEffect(() => {
    if (!loading) return;
    setStepIdx(0);
    const interval = setInterval(() => {
      setStepIdx((prev) => (prev < pipelineSteps.length - 1 ? prev + 1 : prev));
    }, 550);
    return () => clearInterval(interval);
  }, [loading]);

  const loadSample = async (sampleId: string) => {
    setError('');
    try {
      const sample = await api.sampleDetail(sampleId);
      setInputMode('text');
      setTitle(sample.title);
      setText(sample.text);
      notify('success', `Loaded sample: ${sample.title}`);
    } catch (err) {
      notify('error', err instanceof Error ? err.message : 'Could not load sample.');
    }
  };

  const handleFilePick = (file: File | undefined) => {
    if (!file) return;
    const ext = file.name.split('.').pop()?.toLowerCase() ?? '';
    if (!['pdf', 'txt', 'md'].includes(ext)) {
      setError('Unsupported file format. Please upload a PDF, TXT, or MD file.');
      return;
    }
    setError('');
    setSelectedFile(file);
    if (!title.trim()) {
      setTitle(file.name.replace(/\.[^/.]+$/, '').replace(/[_-]+/g, ' '));
    }
  };

  const handleAnalyze = async () => {
    setError('');
    if (inputMode === 'upload' && !selectedFile) {
      setError('Please choose a PDF, TXT, or MD contract file first.');
      return;
    }
    if (inputMode === 'text' && text.trim().length < 20) {
      setError('Please paste at least 20 characters of contract text.');
      return;
    }

    setLoading(true);
    try {
      const res =
        inputMode === 'upload' && selectedFile
          ? await api.uploadContract(selectedFile, title)
          : await api.analyzeText({
              title: title.trim() || 'Untitled Contract',
              text: text.trim(),
              save_to_vault: true,
            });
      notify('success', `Analyzed "${res.document.title}" — ${res.document.risk_level.toUpperCase()} risk (${res.document.risk_score}/100).`);
      onAnalyzed(res.document);
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Analysis failed.';
      setError(message);
      notify('error', message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6 animate-fade-in">
      <div>
        <p className="text-xs font-semibold uppercase tracking-[0.16em] text-tealbrand-700 mb-1">
          Extraction Studio
        </p>
        <h1 className="font-display text-3xl sm:text-4xl font-medium text-ink-900 tracking-tight">
          Analyze a Contract
        </h1>
        <p className="mt-1 text-sm text-ink-500">
          Upload a digital or scanned PDF, drop a text file, or paste clauses directly for instant
          entity extraction and risk scoring.
        </p>
      </div>

      {/* Quick sample bar */}
      {samples.length > 0 && (
        <div className="flex flex-wrap items-center gap-2 rounded-2xl border border-ivory-300 bg-white px-4 py-3 shadow-card">
          <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-ink-500 mr-1">
            <Sparkles className="h-3.5 w-3.5 text-amber-600" />
            Try sample:
          </span>
          {samples.map((s) => (
            <button
              key={s.id}
              type="button"
              onClick={() => loadSample(s.id)}
              className="rounded-full border border-ivory-300 bg-ivory-50 px-3 py-1 text-xs font-medium text-ink-900 hover:border-tealbrand-700/40 hover:bg-tealbrand-50 hover:text-tealbrand-900 transition"
            >
              {s.category.split(' (')[0]}
            </button>
          ))}
        </div>
      )}

      <div className="grid lg:grid-cols-12 gap-6">
        <div className="lg:col-span-8 rounded-2xl border border-ivory-300 bg-white p-6 shadow-card space-y-5">
          {/* Input Mode Toggle */}
          <div className="flex rounded-xl bg-ivory-100 p-1 border border-ivory-300/80 max-w-xs">
            <button
              type="button"
              onClick={() => setInputMode('upload')}
              className={`flex-1 rounded-lg py-2 text-xs font-semibold transition ${
                inputMode === 'upload'
                  ? 'bg-white text-ink-900 shadow-sm'
                  : 'text-ink-500 hover:text-ink-900'
              }`}
            >
              Upload File
            </button>
            <button
              type="button"
              onClick={() => setInputMode('text')}
              className={`flex-1 rounded-lg py-2 text-xs font-semibold transition ${
                inputMode === 'text'
                  ? 'bg-white text-ink-900 shadow-sm'
                  : 'text-ink-500 hover:text-ink-900'
              }`}
            >
              Paste Text
            </button>
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-ink-500 mb-1.5">
              Contract Title
            </label>
            <input
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="e.g., Northstar Cloud Master Services Agreement"
              className="w-full rounded-xl border border-ivory-300 bg-ivory-50 px-3.5 py-2.5 text-sm text-ink-900 outline-none focus:border-tealbrand-700 focus:bg-white focus:ring-2 focus:ring-tealbrand-700/15 transition"
            />
          </div>

          {inputMode === 'upload' ? (
            <div
              onDragOver={(e) => {
                e.preventDefault();
                setDragActive(true);
              }}
              onDragLeave={() => setDragActive(false)}
              onDrop={(e) => {
                e.preventDefault();
                setDragActive(false);
                handleFilePick(e.dataTransfer.files?.[0]);
              }}
              onClick={() => fileInputRef.current?.click()}
              className={`cursor-pointer rounded-2xl border-2 border-dashed p-10 text-center transition ${
                dragActive
                  ? 'border-tealbrand-700 bg-tealbrand-50/70'
                  : selectedFile
                  ? 'border-tealbrand-700/50 bg-tealbrand-50/30'
                  : 'border-ivory-300 bg-ivory-50/60 hover:border-tealbrand-700/40'
              }`}
            >
              <input
                ref={fileInputRef}
                type="file"
                accept=".pdf,.txt,.md"
                className="hidden"
                onChange={(e) => handleFilePick(e.target.files?.[0])}
              />
              {selectedFile ? (
                <div className="space-y-2">
                  <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-xl bg-tealbrand-100 text-tealbrand-700">
                    <FileText className="h-6 w-6" />
                  </div>
                  <p className="text-sm font-semibold text-ink-900">{selectedFile.name}</p>
                  <p className="font-mono text-xs text-ink-500">
                    {(selectedFile.size / 1024).toFixed(1)} KB · Ready to analyze
                  </p>
                  <button
                    type="button"
                    onClick={(e) => {
                      e.stopPropagation();
                      setSelectedFile(null);
                    }}
                    className="text-xs font-semibold text-red-700 hover:underline"
                  >
                    Remove file
                  </button>
                </div>
              ) : (
                <div className="space-y-2">
                  <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-xl bg-white border border-ivory-300 text-ink-500">
                    <Upload className="h-5 w-5" />
                  </div>
                  <p className="text-sm font-semibold text-ink-900">
                    Drop your contract here or click to browse
                  </p>
                  <p className="text-xs text-ink-500">
                    Supports PDF (digital &amp; scanned via OCR in Docker), TXT, and MD up to 15 MB
                  </p>
                </div>
              )}
            </div>
          ) : (
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-ink-500 mb-1.5">
                Contract Text
              </label>
              <textarea
                rows={12}
                value={text}
                onChange={(e) => setText(e.target.value)}
                placeholder="Paste the full text or excerpt of a legal agreement here..."
                className="w-full rounded-xl border border-ivory-300 bg-ivory-50 p-4 text-sm leading-relaxed text-ink-900 outline-none focus:border-tealbrand-700 focus:bg-white focus:ring-2 focus:ring-tealbrand-700/15 transition font-sans"
              />
              <p className="mt-1.5 text-right font-mono text-[11px] text-ink-400">
                {text.trim() ? text.trim().split(/\s+/).length : 0} words
              </p>
            </div>
          )}

          {error && (
            <div className="flex items-start gap-2 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
              <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
              <span>{error}</span>
            </div>
          )}

          <div className="flex items-center justify-end gap-3 pt-1">
            <button
              type="button"
              disabled={loading}
              onClick={handleAnalyze}
              className="inline-flex items-center gap-2 rounded-xl bg-tealbrand-700 px-6 py-3 text-sm font-semibold text-white shadow-sm hover:bg-tealbrand-800 disabled:opacity-60 transition"
            >
              {loading ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Analyzing…
                </>
              ) : (
                <>
                  <Sparkles className="h-4 w-4" />
                  Run Analysis &amp; Save to Vault
                </>
              )}
            </button>
          </div>
        </div>

        {/* Right Info / Live Pipeline Panel */}
        <div className="lg:col-span-4 space-y-4">
          <div className="rounded-2xl border border-ivory-300 bg-white p-6 shadow-card">
            <h3 className="font-display text-xl font-medium text-ink-900 mb-3">
              Analysis Pipeline
            </h3>
            <ul className="space-y-3">
              {pipelineSteps.map((step, idx) => {
                const done = loading && idx < stepIdx;
                const active = loading && idx === stepIdx;
                return (
                  <li key={step} className="flex items-start gap-3 text-xs">
                    <span
                      className={`mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full font-mono text-[10px] font-semibold ${
                        done
                          ? 'bg-tealbrand-700 text-white'
                          : active
                          ? 'bg-amber-100 text-amber-800 ring-2 ring-amber-400/40'
                          : 'bg-ivory-200 text-ink-500'
                      }`}
                    >
                      {done ? <CheckCircle2 className="h-3.5 w-3.5" /> : idx + 1}
                    </span>
                    <span
                      className={`leading-relaxed ${
                        active ? 'font-semibold text-ink-900' : 'text-ink-500'
                      }`}
                    >
                      {step}
                    </span>
                  </li>
                );
              })}
            </ul>
          </div>

          <div className="rounded-2xl border border-ivory-300 bg-ink-900 p-6 text-ivory-100">
            <h4 className="font-display text-lg font-medium text-white mb-2">
              What gets extracted
            </h4>
            <ul className="space-y-2 text-xs text-ivory-300/85">
              <li>• Parties, companies &amp; offer-letter recipients</li>
              <li>• Dates across ISO, slash, and long-form formats</li>
              <li>• Multi-currency amounts (USD, EUR, GBP, INR)</li>
              <li>• Notice periods &amp; governing-law jurisdictions</li>
              <li>• 10 clause families with severity &amp; risk points</li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
}
