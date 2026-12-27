import { useState, type FormEvent } from 'react';
import { ArrowRight, CheckCircle2, FileSearch, Scale, ShieldCheck } from 'lucide-react';
import { api, setStoredToken } from '../api';
import type { User } from '../types';

export function AuthView({
  onAuthenticated,
}: {
  onAuthenticated: (user: User) => void;
}) {
  const [mode, setMode] = useState<'login' | 'register'>('login');
  const [fullName, setFullName] = useState('');
  const [organization, setOrganization] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const res =
        mode === 'register'
          ? await api.register({ full_name: fullName, email, password, organization })
          : await api.login({ email, password });
      setStoredToken(res.access_token);
      onAuthenticated(res.user);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Authentication failed.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen grid lg:grid-cols-12 bg-ivory-100">
      {/* Left Editorial Brand Panel */}
      <aside className="hidden lg:flex lg:col-span-6 xl:col-span-7 flex-col justify-between bg-ink-900 text-ivory-100 p-12 relative overflow-hidden">
        <div
          className="pointer-events-none absolute inset-0 opacity-[0.07]"
          style={{
            backgroundImage:
              'radial-gradient(circle at 15% 20%, #2dd4bf 0%, transparent 45%), radial-gradient(circle at 85% 80%, #d97706 0%, transparent 40%)',
          }}
        />
        <div className="relative flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-tealbrand-700 text-white shadow-sm">
            <Scale className="h-5 w-5" />
          </div>
          <div>
            <p className="font-display text-2xl font-medium tracking-tight text-white">VeriClause</p>
            <p className="text-[11px] uppercase tracking-[0.18em] text-ivory-300/75">
              Contract Intelligence
            </p>
          </div>
        </div>

        <div className="relative max-w-xl my-auto py-12">
          <p className="inline-flex items-center gap-2 rounded-full border border-white/15 bg-white/5 px-3.5 py-1 text-xs font-medium text-teal-200 mb-6">
            <ShieldCheck className="h-3.5 w-3.5" />
            Hybrid NLP · Clause Risk Scoring · Private Vault
          </p>
          <h1 className="font-display text-4xl xl:text-5xl font-normal leading-[1.12] text-white mb-6">
            Turn dense legal agreements into clear, defensible insight.
          </h1>
          <p className="text-base leading-relaxed text-ivory-300/85 mb-10">
            Upload PDF or text contracts to extract parties, dates, multi-currency amounts, and ten
            critical clause families—complete with explainable 0–100 risk scores and side-by-side
            comparison.
          </p>

          <div className="grid sm:grid-cols-2 gap-4">
            {[
              {
                icon: FileSearch,
                title: 'Entity & Span Highlighting',
                desc: 'Interactive view linking parties, dates, amounts, and termination language.',
              },
              {
                icon: CheckCircle2,
                title: 'Compare & Export Reports',
                desc: 'Diff risk exposure across drafts and export structured JSON, CSV, or Markdown.',
              },
            ].map((item) => (
              <div
                key={item.title}
                className="rounded-xl border border-white/10 bg-white/[0.04] p-4 backdrop-blur-sm"
              >
                <item.icon className="h-5 w-5 text-teal-300 mb-2.5" />
                <h3 className="text-sm font-semibold text-white mb-1">{item.title}</h3>
                <p className="text-xs leading-relaxed text-ivory-300/75">{item.desc}</p>
              </div>
            ))}
          </div>
        </div>

        <div className="relative flex items-center justify-between text-xs text-ivory-300/60 border-t border-white/10 pt-5">
          <span>Evolved from LexiScan-Auto with full-stack legal review workflows.</span>
          <span className="font-mono">v2.0</span>
        </div>
      </aside>

      {/* Right Auth Form Panel */}
      <main className="lg:col-span-6 xl:col-span-5 flex items-center justify-center p-6 sm:p-10">
        <div className="w-full max-w-md animate-slide-up">
          <div className="lg:hidden flex items-center gap-2.5 mb-8">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-tealbrand-700 text-white">
              <Scale className="h-5 w-5" />
            </div>
            <span className="font-display text-2xl font-medium text-ink-900">VeriClause</span>
          </div>

          <div className="rounded-2xl border border-ivory-300 bg-white p-8 shadow-card">
            <div className="flex rounded-xl bg-ivory-100 p-1 mb-7 border border-ivory-300/80">
              <button
                type="button"
                onClick={() => {
                  setMode('login');
                  setError('');
                }}
                className={`flex-1 rounded-lg py-2 text-sm font-semibold transition ${
                  mode === 'login'
                    ? 'bg-white text-ink-900 shadow-sm'
                    : 'text-ink-500 hover:text-ink-900'
                }`}
              >
                Sign In
              </button>
              <button
                type="button"
                onClick={() => {
                  setMode('register');
                  setError('');
                }}
                className={`flex-1 rounded-lg py-2 text-sm font-semibold transition ${
                  mode === 'register'
                    ? 'bg-white text-ink-900 shadow-sm'
                    : 'text-ink-500 hover:text-ink-900'
                }`}
              >
                Create Account
              </button>
            </div>

            <h2 className="font-display text-2xl font-medium text-ink-900 mb-1">
              {mode === 'login' ? 'Welcome back' : 'Set up your workspace'}
            </h2>
            <p className="text-sm text-ink-500 mb-6">
              {mode === 'login'
                ? 'Access your private contract vault and review queue.'
                : 'Create a local account to analyze, store, and compare contracts.'}
            </p>

            {error && (
              <div className="mb-5 rounded-xl border border-red-200 bg-red-50 px-3.5 py-2.5 text-sm text-red-800">
                {error}
              </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-4">
              {mode === 'register' && (
                <>
                  <div>
                    <label className="block text-xs font-semibold uppercase tracking-wider text-ink-500 mb-1.5">
                      Full Name
                    </label>
                    <input
                      type="text"
                      required
                      value={fullName}
                      onChange={(e) => setFullName(e.target.value)}
                      placeholder="Aarav Mehta"
                      className="w-full rounded-xl border border-ivory-300 bg-ivory-50 px-3.5 py-2.5 text-sm text-ink-900 outline-none focus:border-tealbrand-700 focus:bg-white focus:ring-2 focus:ring-tealbrand-700/15 transition"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold uppercase tracking-wider text-ink-500 mb-1.5">
                      Organization <span className="font-normal lowercase text-ink-400">(optional)</span>
                    </label>
                    <input
                      type="text"
                      value={organization}
                      onChange={(e) => setOrganization(e.target.value)}
                      placeholder="Mehta Legal Advisory"
                      className="w-full rounded-xl border border-ivory-300 bg-ivory-50 px-3.5 py-2.5 text-sm text-ink-900 outline-none focus:border-tealbrand-700 focus:bg-white focus:ring-2 focus:ring-tealbrand-700/15 transition"
                    />
                  </div>
                </>
              )}

              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-ink-500 mb-1.5">
                  Email Address
                </label>
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="name@company.com"
                  className="w-full rounded-xl border border-ivory-300 bg-ivory-50 px-3.5 py-2.5 text-sm text-ink-900 outline-none focus:border-tealbrand-700 focus:bg-white focus:ring-2 focus:ring-tealbrand-700/15 transition"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-ink-500 mb-1.5">
                  Password
                </label>
                <input
                  type="password"
                  required
                  minLength={mode === 'register' ? 8 : 1}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder={mode === 'register' ? 'Minimum 8 characters' : 'Enter your password'}
                  className="w-full rounded-xl border border-ivory-300 bg-ivory-50 px-3.5 py-2.5 text-sm text-ink-900 outline-none focus:border-tealbrand-700 focus:bg-white focus:ring-2 focus:ring-tealbrand-700/15 transition"
                />
              </div>

              <button
                type="submit"
                disabled={loading}
                className="w-full mt-2 inline-flex items-center justify-center gap-2 rounded-xl bg-tealbrand-700 px-4 py-3 text-sm font-semibold text-white shadow-sm hover:bg-tealbrand-800 disabled:opacity-60 transition"
              >
                {loading
                  ? mode === 'login'
                    ? 'Signing in…'
                    : 'Creating account…'
                  : mode === 'login'
                  ? 'Sign In to Workspace'
                  : 'Create Workspace'}
                {!loading && <ArrowRight className="h-4 w-4" />}
              </button>
            </form>
          </div>
          <p className="mt-4 text-center text-xs text-ink-400">
            All contracts are persisted locally inside your isolated SQLite workspace.
          </p>
        </div>
      </main>
    </div>
  );
}
