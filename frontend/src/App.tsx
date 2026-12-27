import { useCallback, useEffect, useState } from 'react';
import {
  Activity,
  FilePlus2,
  FolderOpen,
  GitCompareArrows,
  LayoutDashboard,
  LogOut,
  Menu,
  Scale,
  X,
} from 'lucide-react';
import { api, getStoredToken, setStoredToken } from './api';
import type { AnalyticsSummary, ContractDocument, User } from './types';
import { AuthView } from './components/AuthView';
import { DashboardView } from './components/DashboardView';
import { AnalyzerView } from './components/AnalyzerView';
import { VaultView } from './components/VaultView';
import { DocumentDetailView } from './components/DocumentDetailView';
import { CompareView } from './components/CompareView';
import { SystemView } from './components/SystemView';
import { ToastContainer, type ToastMessage } from './components/Toast';

type NavTab = 'dashboard' | 'analyze' | 'vault' | 'compare' | 'system';

export function App() {
  const [user, setUser] = useState<User | null>(null);
  const [checkingAuth, setCheckingAuth] = useState(true);
  const [activeTab, setActiveTab] = useState<NavTab>('dashboard');
  const [selectedDoc, setSelectedDoc] = useState<ContractDocument | null>(null);
  const [analytics, setAnalytics] = useState<AnalyticsSummary | null>(null);
  const [loadingAnalytics, setLoadingAnalytics] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [toasts, setToasts] = useState<ToastMessage[]>([]);

  const notify = useCallback((type: 'success' | 'error', text: string) => {
    const id = Date.now() + Math.random();
    setToasts((prev) => [...prev.slice(-1), { id, type, text }]);
    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, 2800);
  }, []);

  const refreshAnalytics = useCallback(async () => {
    setLoadingAnalytics(true);
    try {
      const data = await api.analytics();
      setAnalytics(data);
    } catch {
      // keep existing state
    } finally {
      setLoadingAnalytics(false);
    }
  }, []);

  useEffect(() => {
    const token = getStoredToken();
    if (!token) {
      setCheckingAuth(false);
      return;
    }
    api
      .me()
      .then((res) => setUser(res.user))
      .catch(() => {
        setStoredToken(null);
        setUser(null);
      })
      .finally(() => setCheckingAuth(false));
  }, []);

  useEffect(() => {
    if (user && activeTab === 'dashboard') {
      refreshAnalytics();
    }
  }, [user, activeTab, refreshAnalytics]);

  const openDocument = async (id: string) => {
    try {
      const res = await api.getDocument(id);
      setSelectedDoc(res.document);
      setActiveTab('vault');
    } catch (err) {
      notify('error', err instanceof Error ? err.message : 'Unable to open contract.');
    }
  };

  const handleSignOut = () => {
    setStoredToken(null);
    setUser(null);
    setSelectedDoc(null);
    setAnalytics(null);
    setActiveTab('dashboard');
  };

  if (checkingAuth) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-ivory-100">
        <div className="flex flex-col items-center gap-3">
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-tealbrand-700 text-white animate-pulse">
            <Scale className="h-6 w-6" />
          </div>
          <p className="font-display text-lg text-ink-700">Loading VeriClause…</p>
        </div>
      </div>
    );
  }

  if (!user) {
    return (
      <>
        <AuthView
          onAuthenticated={(authedUser) => {
            setUser(authedUser);
            notify('success', `Signed in as ${authedUser.full_name}.`);
          }}
        />
        <ToastContainer
          toasts={toasts}
          onDismiss={(id) => setToasts((p) => p.filter((t) => t.id !== id))}
        />
      </>
    );
  }

  const navItems: Array<{ id: NavTab; label: string; icon: typeof LayoutDashboard }> = [
    { id: 'dashboard', label: 'Overview', icon: LayoutDashboard },
    { id: 'analyze', label: 'Analyze Contract', icon: FilePlus2 },
    { id: 'vault', label: 'Contract Vault', icon: FolderOpen },
    { id: 'compare', label: 'Compare Drafts', icon: GitCompareArrows },
    { id: 'system', label: 'System & API', icon: Activity },
  ];

  const handleNavClick = (tab: NavTab) => {
    setActiveTab(tab);
    setSelectedDoc(null);
    setMobileMenuOpen(false);
  };

  return (
    <div className="min-h-screen flex bg-ivory-100 text-ink-900">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:flex w-64 shrink-0 flex-col bg-ink-900 text-ivory-100 sticky top-0 h-screen border-r border-white/5">
        <div className="px-6 py-6 flex items-center gap-3 border-b border-white/10">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-tealbrand-700 text-white">
            <Scale className="h-5 w-5" />
          </div>
          <div>
            <p className="font-display text-xl font-medium leading-none text-white">VeriClause</p>
            <p className="mt-1 text-[10px] uppercase tracking-[0.18em] text-ivory-300/65">
              Legal Workbench
            </p>
          </div>
        </div>

        <nav className="flex-1 px-3 py-5 space-y-1">
          {navItems.map((item) => {
            const active = activeTab === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => handleNavClick(item.id)}
                className={`w-full flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition ${
                  active
                    ? 'bg-tealbrand-700 text-white shadow-sm'
                    : 'text-ivory-300/80 hover:bg-white/5 hover:text-white'
                }`}
              >
                <item.icon className="h-4 w-4 shrink-0" />
                {item.label}
              </button>
            );
          })}
        </nav>

        <div className="p-4 border-t border-white/10 space-y-3">
          <div className="rounded-xl bg-white/5 px-3.5 py-3">
            <p className="text-sm font-semibold text-white truncate">{user.full_name}</p>
            <p className="text-[11px] text-ivory-300/65 truncate">{user.email}</p>
          </div>
          <button
            type="button"
            onClick={handleSignOut}
            className="w-full flex items-center justify-center gap-2 rounded-xl border border-white/10 px-3 py-2 text-xs font-semibold text-ivory-300/85 hover:bg-white/5 hover:text-white transition"
          >
            <LogOut className="h-3.5 w-3.5" />
            Sign Out
          </button>
        </div>
      </aside>

      {/* Main Column */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Mobile Header */}
        <header className="lg:hidden sticky top-0 z-30 flex items-center justify-between bg-ink-900 text-white px-4 py-3 shadow-sm">
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-tealbrand-700">
              <Scale className="h-4 w-4" />
            </div>
            <span className="font-display text-xl font-medium">VeriClause</span>
          </div>
          <button
            type="button"
            onClick={() => setMobileMenuOpen((v) => !v)}
            className="rounded-lg p-1.5 hover:bg-white/10"
            aria-label="Toggle menu"
          >
            {mobileMenuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </header>

        {/* Mobile Drawer */}
        {mobileMenuOpen && (
          <div className="lg:hidden bg-ink-900 text-ivory-100 border-b border-white/10 px-3 py-3 space-y-1">
            {navItems.map((item) => (
              <button
                key={item.id}
                type="button"
                onClick={() => handleNavClick(item.id)}
                className={`w-full flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium ${
                  activeTab === item.id ? 'bg-tealbrand-700 text-white' : 'text-ivory-300/85'
                }`}
              >
                <item.icon className="h-4 w-4" />
                {item.label}
              </button>
            ))}
            <button
              type="button"
              onClick={handleSignOut}
              className="w-full flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium text-red-300 hover:bg-white/5"
            >
              <LogOut className="h-4 w-4" />
              Sign Out
            </button>
          </div>
        )}

        <main className="flex-1 mx-auto w-full max-w-6xl px-4 sm:px-8 py-7 sm:py-9">
          {selectedDoc ? (
            <DocumentDetailView
              document={selectedDoc}
              onBack={() => {
                setSelectedDoc(null);
                refreshAnalytics();
              }}
              onUpdated={(updated) => setSelectedDoc(updated)}
              onDeleted={() => {
                setSelectedDoc(null);
                refreshAnalytics();
              }}
              notify={notify}
            />
          ) : activeTab === 'dashboard' ? (
            <DashboardView
              data={analytics}
              loading={loadingAnalytics}
              userName={user.full_name}
              onNavigate={(tab) => handleNavClick(tab)}
              onOpenDocument={openDocument}
            />
          ) : activeTab === 'analyze' ? (
            <AnalyzerView
              onAnalyzed={(doc) => {
                setSelectedDoc(doc);
                setActiveTab('vault');
                refreshAnalytics();
              }}
              notify={notify}
            />
          ) : activeTab === 'vault' ? (
            <VaultView
              onOpenDocument={openDocument}
              onNewAnalysis={() => handleNavClick('analyze')}
              notify={notify}
            />
          ) : activeTab === 'compare' ? (
            <CompareView notify={notify} />
          ) : (
            <SystemView />
          )}
        </main>

        <footer className="px-8 py-4 border-t border-ivory-300/70 text-[11px] text-ink-400 flex flex-wrap items-center justify-between gap-2">
          <span>VeriClause v2.0 — Legal Contract Intelligence Workbench</span>
          <span>Derived from LexiScan-Auto (credit: Sharon Hanna A &amp; Samyuktha Vijayakumar)</span>
        </footer>
      </div>

      <ToastContainer
        toasts={toasts}
        onDismiss={(id) => setToasts((p) => p.filter((t) => t.id !== id))}
      />
    </div>
  );
}

export default App;
