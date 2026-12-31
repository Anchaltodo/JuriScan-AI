import { FormEvent, useEffect, useState } from 'react';
import {
  AlertTriangle,
  BookOpen,
  CheckCircle2,
  Loader2,
  MessageSquare,
  Quote,
  RefreshCw,
  Send,
  ShieldCheck,
  Sparkles,
  Trash2,
} from 'lucide-react';
import { api } from '../api';
import type { AiInsights, AiQaMessage, AiStatus } from '../types';
import { RiskBadge } from './RiskBadge';

const DEFAULT_STARTER_QUESTIONS = [
  'What are the termination and notice requirements?',
  'What payment obligations or penalties are mentioned?',
  'Are there any liability limits or indemnification terms?',
  'Does this contract automatically renew?',
];

export function AiAssistantPanel({
  documentId,
  notify,
}: {
  documentId: string;
  notify: (type: 'success' | 'error', text: string) => void;
}) {
  const [loading, setLoading] = useState(true);
  const [aiStatus, setAiStatus] = useState<AiStatus | null>(null);
  const [insights, setInsights] = useState<AiInsights | null>(null);
  const [messages, setMessages] = useState<AiQaMessage[]>([]);
  const [analyzing, setAnalyzing] = useState(false);
  const [asking, setAsking] = useState(false);
  const [clearing, setClearing] = useState(false);
  const [question, setQuestion] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError('');
    api
      .getAiState(documentId)
      .then((res) => {
        if (!active) return;
        setAiStatus(res.ai);
        setInsights(res.insights);
        setMessages(res.messages);
      })
      .catch((err) => {
        if (!active) return;
        setError(err instanceof Error ? err.message : 'Unable to load AI assistant state.');
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [documentId]);

  const handleAnalyze = async (force = false) => {
    setAnalyzing(true);
    setError('');
    try {
      const res = await api.runAiAnalysis(documentId, force);
      setInsights(res.insights);
      notify('success', res.cached ? 'Loaded cached AI analysis.' : 'AI summary and clause analysis generated.');
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'AI analysis failed.';
      setError(msg);
      notify('error', msg);
    } finally {
      setAnalyzing(false);
    }
  };

  const submitQuestion = async (textToAsk: string) => {
    const trimmed = textToAsk.trim();
    if (trimmed.length < 3 || asking) return;
    setAsking(true);
    setError('');
    try {
      const res = await api.askContractQuestion(documentId, trimmed);
      setMessages((prev) => [...prev, res.user_message, res.assistant_message]);
      setQuestion('');
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Could not answer your question.';
      setError(msg);
      notify('error', msg);
    } finally {
      setAsking(false);
    }
  };

  const handleFormSubmit = (e: FormEvent) => {
    e.preventDefault();
    submitQuestion(question);
  };

  const handleClearHistory = async () => {
    setClearing(true);
    try {
      await api.clearAiHistory(documentId);
      setMessages([]);
      notify('success', 'Q&A history cleared.');
    } catch (err) {
      notify('error', err instanceof Error ? err.message : 'Failed to clear history.');
    } finally {
      setClearing(false);
    }
  };

  if (loading) {
    return (
      <div className="rounded-2xl border border-ivory-300 bg-white p-10 flex items-center justify-center gap-2.5 text-sm text-ink-500 shadow-card">
        <Loader2 className="h-4 w-4 animate-spin text-tealbrand-700" />
        Loading AI Assistant…
      </div>
    );
  }

  const starterQuestions =
    insights?.suggested_questions && insights.suggested_questions.length > 0
      ? insights.suggested_questions
      : DEFAULT_STARTER_QUESTIONS;

  return (
    <div className="space-y-6">
      {/* Header / Action Card */}
      <div className="rounded-2xl border border-ivory-300 bg-white p-6 shadow-card">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-2">
              <span className="inline-flex items-center gap-1.5 rounded-full bg-tealbrand-50 px-2.5 py-0.5 text-[11px] font-semibold text-tealbrand-800">
                <Sparkles className="h-3 w-3" />
                Gemini On-Demand Analysis
              </span>
              {aiStatus && (
                <span className="font-mono text-[11px] text-ink-500">
                  model: {aiStatus.model}
                </span>
              )}
              <span className="inline-flex items-center gap-1 font-mono text-[11px] text-ink-500">
                <ShieldCheck className="h-3 w-3 text-tealbrand-700" />
                store=false
              </span>
            </div>
            <h2 className="font-display text-2xl font-medium text-ink-900">
              AI Legal Document Assistant
            </h2>
            <p className="text-xs text-ink-500">
              Grounded strictly in the extracted text of this contract. Nothing is run automatically until you click Analyze or ask a question.
            </p>
          </div>

          <div className="flex items-center gap-2 shrink-0">
            <button
              type="button"
              disabled={analyzing || (aiStatus !== null && !aiStatus.available)}
              onClick={() => handleAnalyze(Boolean(insights))}
              className="inline-flex items-center gap-2 rounded-xl bg-tealbrand-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-tealbrand-800 disabled:opacity-60 transition"
            >
              {analyzing ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : insights ? (
                <RefreshCw className="h-4 w-4" />
              ) : (
                <Sparkles className="h-4 w-4" />
              )}
              {analyzing
                ? 'Analyzing…'
                : insights
                ? 'Regenerate Summary'
                : 'Analyze with Gemini'}
            </button>
          </div>
        </div>

        {aiStatus && !aiStatus.available && (
          <div className="mt-4 flex items-start gap-2.5 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-xs text-amber-900">
            <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5 text-amber-700" />
            <div>
              <p className="font-semibold">Gemini AI is not yet enabled on the server.</p>
              <p className="mt-0.5 text-amber-800">
                {!aiStatus.sdk_available
                  ? 'Install google-genai on the backend (pip install -r requirements.txt).'
                  : 'Set GEMINI_API_KEY in the backend .env file or container environment and restart the server.'}
              </p>
            </div>
          </div>
        )}

        {error && (
          <div className="mt-4 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-xs text-red-800">
            {error}
          </div>
        )}
      </div>

      {/* Insights Section */}
      {insights ? (
        <div className="space-y-5">
          <div className="rounded-2xl border border-ivory-300 bg-white p-6 shadow-card space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <BookOpen className="h-5 w-5 text-tealbrand-700" />
                <h3 className="font-display text-xl font-medium text-ink-900">
                  Executive Summary
                </h3>
              </div>
              <span className="font-mono text-[11px] text-ink-400">
                Generated {new Date(insights.generated_at).toLocaleString()}
              </span>
            </div>

            {insights.truncated && (
              <div className="rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-900">
                This contract exceeded the configured character limit and was partially truncated for AI analysis.
              </div>
            )}

            <p className="text-sm leading-relaxed text-ink-700">{insights.executive_summary}</p>

            {insights.key_points.length > 0 && (
              <div className="pt-2">
                <p className="text-xs font-semibold uppercase tracking-wider text-ink-500 mb-2">
                  Key Takeaways
                </p>
                <ul className="space-y-1.5">
                  {insights.key_points.map((point, idx) => (
                    <li key={idx} className="flex items-start gap-2 text-sm text-ink-700">
                      <span className="mt-1.5 h-1.5 w-1.5 rounded-full bg-tealbrand-700 shrink-0" />
                      <span>{point}</span>
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {insights.parties_and_obligations.length > 0 && (
              <div className="pt-3 border-t border-ivory-200">
                <p className="text-xs font-semibold uppercase tracking-wider text-ink-500 mb-2.5">
                  Parties &amp; Key Obligations
                </p>
                <div className="grid sm:grid-cols-2 gap-3">
                  {insights.parties_and_obligations.map((item, idx) => (
                    <div
                      key={idx}
                      className="rounded-xl border border-ivory-300 bg-ivory-50/70 p-3.5"
                    >
                      <p className="text-xs font-semibold text-ink-900">{item.party}</p>
                      <p className="mt-1 text-xs leading-relaxed text-ink-600">
                        {item.obligations}
                      </p>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* Important Clauses */}
          {insights.important_clauses.length > 0 && (
            <div className="rounded-2xl border border-ivory-300 bg-white p-6 shadow-card space-y-4">
              <div className="flex items-center justify-between gap-2">
                <h3 className="font-display text-xl font-medium text-ink-900">
                  Important Clauses Identified ({insights.important_clauses.length})
                </h3>
              </div>
              <div className="space-y-3">
                {insights.important_clauses.map((clause, idx) => (
                  <div
                    key={idx}
                    className="rounded-xl border border-ivory-300 bg-ivory-50/50 p-4 space-y-2.5"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="text-sm font-semibold text-ink-900">{clause.title}</span>
                        <span className="rounded bg-ivory-200 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-ink-600">
                          {clause.category}
                        </span>
                      </div>
                      <RiskBadge level={clause.importance} />
                    </div>
                    <p className="text-sm leading-relaxed text-ink-800">{clause.plain_english}</p>
                    <p className="text-xs text-ink-600">
                      <span className="font-semibold text-ink-700">Why it matters:</span>{' '}
                      {clause.why_it_matters}
                    </p>
                    {clause.quote_verified && clause.excerpt && (
                      <blockquote className="rounded-lg border-l-2 border-tealbrand-700 bg-white px-3 py-2 text-xs italic text-ink-600 space-y-1">
                        <span className="inline-flex items-center gap-1 not-italic text-[10px] font-semibold uppercase tracking-wider text-tealbrand-800">
                          <CheckCircle2 className="h-3 w-3" />
                          Verified contract excerpt
                        </span>
                        <p>&ldquo;{clause.excerpt}&rdquo;</p>
                      </blockquote>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}

          <p className="text-[11px] italic text-ink-500 px-1">{insights.disclaimer}</p>
        </div>
      ) : (
        <div className="rounded-2xl border border-dashed border-ivory-300 bg-ivory-50/60 p-8 text-center space-y-2">
          <Sparkles className="h-6 w-6 text-tealbrand-700 mx-auto" />
          <p className="text-sm font-semibold text-ink-800">
            No AI summary generated for this contract yet
          </p>
          <p className="text-xs text-ink-500 max-w-md mx-auto">
            Click <strong>Analyze with Gemini</strong> above to generate a plain-English summary, party obligations, and important clause breakdown. Results are cached in your private vault.
          </p>
        </div>
      )}

      {/* Contract Q&A Section */}
      <div className="rounded-2xl border border-ivory-300 bg-white p-6 shadow-card space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <MessageSquare className="h-5 w-5 text-tealbrand-700" />
            <h3 className="font-display text-xl font-medium text-ink-900">
              Ask Questions About This Contract
            </h3>
          </div>
          {messages.length > 0 && (
            <button
              type="button"
              disabled={clearing}
              onClick={handleClearHistory}
              className="inline-flex items-center gap-1.5 rounded-lg border border-ivory-300 px-2.5 py-1 text-xs font-semibold text-ink-600 hover:bg-ivory-100 disabled:opacity-60 transition"
            >
              <Trash2 className="h-3.5 w-3.5" />
              Clear history
            </button>
          )}
        </div>

        {/* Starter Question Chips */}
        <div className="flex flex-wrap gap-2">
          {starterQuestions.map((q) => (
            <button
              key={q}
              type="button"
              disabled={asking || (aiStatus !== null && !aiStatus.available)}
              onClick={() => submitQuestion(q)}
              className="rounded-full border border-ivory-300 bg-ivory-50 px-3 py-1.5 text-xs font-medium text-ink-700 hover:border-tealbrand-700 hover:text-tealbrand-800 disabled:opacity-50 transition text-left"
            >
              {q}
            </button>
          ))}
        </div>

        {/* Chat History */}
        {messages.length > 0 && (
          <div className="space-y-3 max-h-[420px] overflow-y-auto pr-1">
            {messages.map((msg) => (
              <div
                key={msg.id}
                className={`rounded-xl p-4 text-sm ${
                  msg.role === 'user'
                    ? 'bg-ink-900 text-ivory-100 ml-8 sm:ml-16'
                    : 'bg-ivory-50 border border-ivory-300 text-ink-800 mr-4 sm:mr-10 space-y-2.5'
                }`}
              >
                <div className="flex items-center justify-between gap-2 mb-1">
                  <span
                    className={`text-[10px] font-semibold uppercase tracking-wider ${
                      msg.role === 'user' ? 'text-ivory-300/75' : 'text-tealbrand-800'
                    }`}
                  >
                    {msg.role === 'user' ? 'You' : 'VeriClause AI'}
                  </span>
                  {msg.role === 'assistant' && msg.found_in_contract === false && (
                    <span className="rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-semibold text-amber-800">
                      Not explicitly found in contract
                    </span>
                  )}
                </div>
                <p className="leading-relaxed whitespace-pre-wrap">{msg.content}</p>
                {msg.role === 'assistant' && msg.citations.length > 0 && (
                  <div className="space-y-1.5 pt-2 border-t border-ivory-200">
                    <p className="inline-flex items-center gap-1 text-[10px] font-semibold uppercase tracking-wider text-ink-500">
                      <Quote className="h-3 w-3 text-tealbrand-700" />
                      Verified citations from contract
                    </p>
                    {msg.citations.map((cite, idx) => (
                      <blockquote
                        key={idx}
                        className="rounded-md border-l-2 border-tealbrand-700 bg-white px-3 py-1.5 text-xs italic text-ink-600"
                      >
                        &ldquo;{cite}&rdquo;
                      </blockquote>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}

        {/* Question Form */}
        <form onSubmit={handleFormSubmit} className="flex gap-2">
          <input
            type="text"
            value={question}
            maxLength={1000}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Ask a question grounded in this contract (e.g., What is the notice period?)"
            disabled={asking || (aiStatus !== null && !aiStatus.available)}
            className="flex-1 rounded-xl border border-ivory-300 bg-ivory-50 px-4 py-2.5 text-sm text-ink-900 outline-none focus:border-tealbrand-700 disabled:opacity-60"
          />
          <button
            type="submit"
            disabled={asking || question.trim().length < 3 || (aiStatus !== null && !aiStatus.available)}
            className="inline-flex items-center gap-2 rounded-xl bg-tealbrand-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-tealbrand-800 disabled:opacity-60 transition shrink-0"
          >
            {asking ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
            Ask
          </button>
        </form>
        <p className="text-[11px] text-ink-400">
          Responses are strictly limited to the extracted text of this contract. Citations are automatically verified against the source text before display.
        </p>
      </div>
    </div>
  );
}
