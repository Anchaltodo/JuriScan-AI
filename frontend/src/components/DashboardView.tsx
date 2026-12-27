import {
  Bar,
  BarChart,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import {
  AlertTriangle,
  ArrowUpRight,
  FilePlus2,
  FileText,
  FolderOpen,
  ShieldAlert,
  Sparkles,
} from 'lucide-react';
import type { AnalyticsSummary } from '../types';
import { RiskBadge, StatusBadge } from './RiskBadge';

export function DashboardView({
  data,
  loading,
  userName,
  onNavigate,
  onOpenDocument,
}: {
  data: AnalyticsSummary | null;
  loading: boolean;
  userName: string;
  onNavigate: (tab: 'analyze' | 'vault' | 'compare') => void;
  onOpenDocument: (id: string) => void;
}) {
  if (loading && !data) {
    return (
      <div className="space-y-6 animate-pulse">
        <div className="h-10 w-64 rounded-lg bg-ivory-200" />
        <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-28 rounded-2xl bg-white border border-ivory-300" />
          ))}
        </div>
        <div className="grid lg:grid-cols-12 gap-5">
          <div className="lg:col-span-5 h-72 rounded-2xl bg-white border border-ivory-300" />
          <div className="lg:col-span-7 h-72 rounded-2xl bg-white border border-ivory-300" />
        </div>
      </div>
    );
  }

  const firstName = userName.split(' ')[0] || 'Counsel';
  const totalDocs = data?.total_documents ?? 0;
  const riskData = data?.risk_distribution ?? [];
  const hasRiskSlices = riskData.some((d) => d.value > 0);

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.16em] text-tealbrand-700 mb-1">
            Executive Overview
          </p>
          <h1 className="font-display text-3xl sm:text-4xl font-medium text-ink-900 tracking-tight">
            Good day, {firstName}
          </h1>
          <p className="mt-1 text-sm text-ink-500">
            Live portfolio risk metrics, extracted clause coverage, and recent reviews.
          </p>
        </div>
        <div className="flex items-center gap-2.5">
          <button
            type="button"
            onClick={() => onNavigate('compare')}
            className="inline-flex items-center gap-2 rounded-xl border border-ivory-300 bg-white px-4 py-2.5 text-sm font-semibold text-ink-900 hover:bg-ivory-200/50 transition"
          >
            Compare Drafts
          </button>
          <button
            type="button"
            onClick={() => onNavigate('analyze')}
            className="inline-flex items-center gap-2 rounded-xl bg-tealbrand-700 px-4 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-tealbrand-800 transition"
          >
            <FilePlus2 className="h-4 w-4" />
            Analyze Contract
          </button>
        </div>
      </div>

      {/* KPI Row */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        {[
          {
            label: 'Contracts Analyzed',
            value: totalDocs,
            sub: `${data?.total_entities_extracted ?? 0} entities indexed`,
            icon: FileText,
            tint: 'bg-tealbrand-50 text-tealbrand-700',
          },
          {
            label: 'Average Risk Score',
            value: `${data?.average_risk_score ?? 0}`,
            suffix: '/100',
            sub:
              (data?.average_risk_score ?? 0) >= 65
                ? 'Elevated exposure'
                : (data?.average_risk_score ?? 0) >= 35
                ? 'Moderate exposure'
                : 'Healthy baseline',
            icon: ShieldAlert,
            tint: 'bg-amber-50 text-amber-700',
          },
          {
            label: 'High-Risk Flagged',
            value: data?.high_risk_count ?? 0,
            sub: 'Require counsel sign-off',
            icon: AlertTriangle,
            tint: 'bg-red-50 text-red-700',
          },
          {
            label: 'Clauses Classified',
            value: data?.total_clauses_detected ?? 0,
            sub: 'Across 10 legal categories',
            icon: Sparkles,
            tint: 'bg-sky-50 text-sky-700',
          },
        ].map((kpi) => (
          <div
            key={kpi.label}
            className="rounded-2xl border border-ivory-300 bg-white p-5 shadow-card hover:shadow-elevated transition-shadow"
          >
            <div className="flex items-start justify-between">
              <span className="text-xs font-semibold uppercase tracking-wider text-ink-500">
                {kpi.label}
              </span>
              <div className={`rounded-lg p-2 ${kpi.tint}`}>
                <kpi.icon className="h-4 w-4" />
              </div>
            </div>
            <div className="mt-3 flex items-baseline gap-1">
              <span className="font-mono text-3xl font-semibold tracking-tight text-ink-900">
                {kpi.value}
              </span>
              {kpi.suffix && <span className="font-mono text-sm text-ink-400">{kpi.suffix}</span>}
            </div>
            <p className="mt-1 text-xs text-ink-500">{kpi.sub}</p>
          </div>
        ))}
      </div>

      {totalDocs === 0 ? (
        <div className="rounded-2xl border border-dashed border-ivory-300 bg-white/80 px-6 py-16 text-center">
          <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-tealbrand-50 text-tealbrand-700 mb-4">
            <FolderOpen className="h-7 w-7" />
          </div>
          <h3 className="font-display text-2xl font-medium text-ink-900 mb-2">
            Your contract vault is ready
          </h3>
          <p className="mx-auto max-w-md text-sm text-ink-500 mb-6">
            Upload a PDF or paste contract text—or load one of the built-in sample agreements (MSA,
            NDA, Offer Letter) to see extraction, highlighting, and risk scoring in seconds.
          </p>
          <button
            type="button"
            onClick={() => onNavigate('analyze')}
            className="inline-flex items-center gap-2 rounded-xl bg-tealbrand-700 px-5 py-2.5 text-sm font-semibold text-white hover:bg-tealbrand-800 transition"
          >
            <FilePlus2 className="h-4 w-4" />
            Run Your First Analysis
          </button>
        </div>
      ) : (
        <>
          {/* Charts */}
          <div className="grid lg:grid-cols-12 gap-5">
            <div className="lg:col-span-5 rounded-2xl border border-ivory-300 bg-white p-6 shadow-card">
              <h3 className="font-display text-xl font-medium text-ink-900">Risk Distribution</h3>
              <p className="text-xs text-ink-500 mb-4">Breakdown of saved agreements by severity</p>
              <div className="h-56">
                {hasRiskSlices ? (
                  <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                      <Pie
                        data={riskData.filter((d) => d.value > 0)}
                        dataKey="value"
                        nameKey="name"
                        innerRadius={56}
                        outerRadius={84}
                        paddingAngle={4}
                        stroke="none"
                      >
                        {riskData
                          .filter((d) => d.value > 0)
                          .map((entry) => (
                            <Cell key={entry.name} fill={entry.color} />
                          ))}
                      </Pie>
                      <Tooltip
                        contentStyle={{
                          borderRadius: '10px',
                          border: '1px solid #E8E3D9',
                          fontSize: '12px',
                        }}
                      />
                    </PieChart>
                  </ResponsiveContainer>
                ) : (
                  <div className="flex h-full items-center justify-center text-sm text-ink-400">
                    No data yet
                  </div>
                )}
              </div>
              <div className="mt-2 flex items-center justify-center gap-5">
                {riskData.map((r) => (
                  <div key={r.name} className="flex items-center gap-2 text-xs text-ink-700">
                    <span className="h-2.5 w-2.5 rounded-full" style={{ background: r.color }} />
                    <span>{r.name}</span>
                    <span className="font-mono font-semibold">{r.value}</span>
                  </div>
                ))}
              </div>
            </div>

            <div className="lg:col-span-7 rounded-2xl border border-ivory-300 bg-white p-6 shadow-card">
              <h3 className="font-display text-xl font-medium text-ink-900">Top Clause Families</h3>
              <p className="text-xs text-ink-500 mb-4">
                Most frequently identified legal provisions across your vault
              </p>
              <div className="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    data={data?.top_clauses ?? []}
                    layout="vertical"
                    margin={{ top: 0, right: 20, left: 10, bottom: 0 }}
                  >
                    <XAxis type="number" allowDecimals={false} tick={{ fontSize: 11, fill: '#5C676D' }} />
                    <YAxis
                      type="category"
                      dataKey="name"
                      width={150}
                      tick={{ fontSize: 11, fill: '#13222A' }}
                    />
                    <Tooltip
                      contentStyle={{
                        borderRadius: '10px',
                        border: '1px solid #E8E3D9',
                        fontSize: '12px',
                      }}
                    />
                    <Bar dataKey="count" fill="#0F5C5C" radius={[0, 6, 6, 0]} barSize={18} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          {/* Recent Contracts Table */}
          <div className="rounded-2xl border border-ivory-300 bg-white shadow-card overflow-hidden">
            <div className="flex items-center justify-between px-6 py-4 border-b border-ivory-300">
              <div>
                <h3 className="font-display text-xl font-medium text-ink-900">Recent Reviews</h3>
                <p className="text-xs text-ink-500">Latest documents analyzed in your workspace</p>
              </div>
              <button
                type="button"
                onClick={() => onNavigate('vault')}
                className="inline-flex items-center gap-1 text-xs font-semibold text-tealbrand-700 hover:text-tealbrand-900"
              >
                View Vault
                <ArrowUpRight className="h-3.5 w-3.5" />
              </button>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="bg-ivory-50 text-[11px] uppercase tracking-wider text-ink-500">
                  <tr>
                    <th className="px-6 py-3 font-semibold">Contract</th>
                    <th className="px-4 py-3 font-semibold">Type</th>
                    <th className="px-4 py-3 font-semibold">Risk</th>
                    <th className="px-4 py-3 font-semibold">Status</th>
                    <th className="px-6 py-3 font-semibold text-right">Words</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-ivory-200">
                  {(data?.recent_documents ?? []).map((doc) => (
                    <tr
                      key={doc.id}
                      onClick={() => onOpenDocument(doc.id)}
                      className="cursor-pointer hover:bg-ivory-100/70 transition"
                    >
                      <td className="px-6 py-3.5 font-medium text-ink-900">{doc.title}</td>
                      <td className="px-4 py-3.5 text-ink-500 text-xs">{doc.document_type}</td>
                      <td className="px-4 py-3.5">
                        <RiskBadge level={doc.risk_level} score={doc.risk_score} />
                      </td>
                      <td className="px-4 py-3.5">
                        <StatusBadge status={doc.status} />
                      </td>
                      <td className="px-6 py-3.5 text-right font-mono text-xs text-ink-500">
                        {doc.word_count.toLocaleString()}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
