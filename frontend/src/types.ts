export type RiskLevel = 'low' | 'medium' | 'high';
export type DocumentStatus = 'draft' | 'reviewed' | 'flagged' | 'approved' | 'archived';

export interface User {
  id: string;
  full_name: string;
  email: string;
  organization: string;
  role: string;
  created_at: string;
}

export interface PartyEntities {
  list: string[];
  company: string | null;
  candidate: string | null;
}

export interface ContractEntities {
  parties: PartyEntities;
  dates: string[];
  amounts: string[];
  termination_clause: string[];
  notice_periods: string[];
  governing_law: string[];
}

export interface ClauseItem {
  category: string;
  label: string;
  severity: RiskLevel;
  matched_keywords: string[];
  text: string;
}

export interface RiskFlag {
  code: string;
  title: string;
  severity: RiskLevel;
  points: number;
  detail: string;
}

export interface HighlightSpan {
  text: string;
  start: number;
  end: number;
  label: 'PARTY' | 'DATE' | 'AMOUNT' | 'CLAUSE';
  source: string;
}

export interface ContractDocument {
  id: string;
  user_id: string;
  title: string;
  filename: string;
  source_type: string;
  extraction_method: string;
  document_type: string;
  status: DocumentStatus;
  risk_score: number;
  risk_level: RiskLevel;
  word_count: number;
  page_count: number;
  summary: string;
  entities: ContractEntities;
  clauses: ClauseItem[];
  risk_flags: RiskFlag[];
  spans: HighlightSpan[];
  notes: string;
  raw_text?: string;
  created_at: string;
  updated_at: string;
}

export interface AnalyticsSummary {
  total_documents: number;
  average_risk_score: number;
  high_risk_count: number;
  total_clauses_detected: number;
  total_entities_extracted: number;
  risk_distribution: Array<{ name: string; value: number; color: string }>;
  document_types: Array<{ name: string; count: number }>;
  top_clauses: Array<{ name: string; count: number }>;
  status_breakdown: Array<{ name: string; count: number }>;
  recent_documents: Array<{
    id: string;
    title: string;
    document_type: string;
    status: DocumentStatus;
    risk_score: number;
    risk_level: RiskLevel;
    word_count: number;
    created_at: string;
  }>;
  recent_activity: Array<{ action: string; target_id: string | null; created_at: string }>;
}

export interface DiffGroup {
  shared: string[];
  only_a: string[];
  only_b: string[];
}

export interface CompareResult {
  document_a: ContractDocument;
  document_b: ContractDocument;
  risk_delta: number;
  verdict: string;
  diff: {
    parties: DiffGroup;
    dates: DiffGroup;
    amounts: DiffGroup;
    clauses: DiffGroup;
    risk_flags: DiffGroup;
  };
}

export interface SampleCatalogItem {
  id: string;
  title: string;
  filename: string;
  category: string;
  size_bytes: number;
}

export interface HealthInfo {
  status: string;
  app: string;
  version: string;
  environment: string;
  max_upload_mb: number;
  ocr: {
    pdfplumber_available: boolean;
    pypdf_available: boolean;
    pytesseract_available: boolean;
    tesseract_binary: string | null;
    ocr_available: boolean;
  };
  nlp: {
    model_loaded: boolean;
    model_labels: string[];
    required_spacy_version: string | null;
    load_error: string | null;
  };
}
