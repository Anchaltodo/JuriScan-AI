import type {
  AiClauseExplanation,
  AiDocumentState,
  AiInsights,
  AiQaMessage,
  AiRiskExplanations,
  AiRiskExplanationsResponse,
  AnalyticsSummary,
  CompareResult,
  ContractDocument,
  DocumentStatus,
  HealthInfo,
  SampleCatalogItem,
  User,
} from './types';

const TOKEN_KEY = 'vericlause_token';

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setStoredToken(token: string | null): void {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getStoredToken();
  const headers = new Headers(options.headers || {});
  if (token) {
    headers.set('Authorization', `Bearer ${token}`);
  }
  if (!(options.body instanceof FormData) && options.body && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }

  const res = await fetch(path, { ...options, headers });
  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const errBody = await res.json();
      if (typeof errBody?.detail === 'string') {
        message = errBody.detail;
      } else if (Array.isArray(errBody?.detail) && errBody.detail[0]?.msg) {
        message = errBody.detail[0].msg;
      }
    } catch {
      // ignore parse failure
    }
    throw new Error(message);
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () => request<HealthInfo>('/api/health'),

  register: (payload: { full_name: string; email: string; password: string; organization: string }) =>
    request<{ access_token: string; user: User }>('/api/auth/register', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  login: (payload: { email: string; password: string }) =>
    request<{ access_token: string; user: User }>('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  me: () => request<{ user: User }>('/api/auth/me'),

  analytics: () => request<AnalyticsSummary>('/api/analytics/summary'),

  samples: () => request<{ samples: SampleCatalogItem[] }>('/api/samples'),

  sampleDetail: (id: string) => request<SampleCatalogItem & { text: string }>(`/api/samples/${id}`),

  listDocuments: (params: {
    search?: string;
    risk_level?: string;
    status?: string;
    document_type?: string;
    sort_by?: string;
    sort_dir?: string;
  }) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v && v !== 'all') qs.set(k, v);
    });
    const suffix = qs.toString() ? `?${qs.toString()}` : '';
    return request<{ documents: ContractDocument[]; total: number }>(`/api/documents${suffix}`);
  },

  getDocument: (id: string) => request<{ document: ContractDocument }>(`/api/documents/${id}`),

  analyzeText: (payload: { title: string; text: string; save_to_vault: boolean }) =>
    request<{ saved: boolean; document: ContractDocument }>('/api/documents/analyze-text', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  uploadContract: (file: File, title?: string) => {
    const form = new FormData();
    form.append('file', file);
    if (title?.trim()) form.append('title', title.trim());
    return request<{ saved: boolean; document: ContractDocument }>('/api/documents/upload', {
      method: 'POST',
      body: form,
    });
  },

  updateDocument: (id: string, payload: { title?: string; status?: DocumentStatus; notes?: string }) =>
    request<{ document: ContractDocument }>(`/api/documents/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),

  deleteDocument: (id: string) =>
    request<{ deleted: boolean; id: string }>(`/api/documents/${id}`, { method: 'DELETE' }),

  compareDocuments: (document_a_id: string, document_b_id: string) =>
    request<CompareResult>('/api/documents/compare', {
      method: 'POST',
      body: JSON.stringify({ document_a_id, document_b_id }),
    }),

  getAiState: (docId: string) =>
    request<AiDocumentState>(`/api/documents/${docId}/ai/insights`),

  runAiAnalysis: (docId: string, force = false) =>
    request<{ cached: boolean; insights: AiInsights }>(
      `/api/documents/${docId}/ai/analyze${force ? '?force=true' : ''}`,
      { method: 'POST' },
    ),

  explainClause: (docId: string, clauseText: string, clauseLabel = '') =>
    request<{ explanation: AiClauseExplanation }>(
      `/api/documents/${docId}/ai/explain-clause`,
      {
        method: 'POST',
        body: JSON.stringify({ clause_text: clauseText, clause_label: clauseLabel }),
      },
    ),

  askContractQuestion: (docId: string, question: string) =>
    request<{
      user_message: AiQaMessage;
      assistant_message: AiQaMessage;
      truncated: boolean;
      disclaimer: string;
    }>(`/api/documents/${docId}/ai/ask`, {
      method: 'POST',
      body: JSON.stringify({ question }),
    }),

  clearAiHistory: (docId: string) =>
    request<{ cleared: boolean; deleted_messages: number }>(
      `/api/documents/${docId}/ai/history`,
      { method: 'DELETE' },
    ),

  getRiskExplanations: (docId: string) =>
    request<AiRiskExplanationsResponse>(
      `/api/documents/${docId}/ai/risk-explanations`,
    ),

  explainRisks: (docId: string, force = false) =>
    request<{ cached: boolean; risk_explanations: AiRiskExplanations }>(
      `/api/documents/${docId}/ai/explain-risks${force ? '?force=true' : ''}`,
      { method: 'POST' },
    ),

  downloadExport: async (id: string, title: string, format: 'json' | 'csv' | 'md') => {
    const token = getStoredToken();
    const res = await fetch(`/api/documents/${id}/export?format=${format}`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!res.ok) throw new Error('Export failed. Please try again.');
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    const safe = title.toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(/^_|_$/g, '') || 'contract';
    link.href = url;
    link.download = `${safe}_vericlause.${format}`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  },
};
