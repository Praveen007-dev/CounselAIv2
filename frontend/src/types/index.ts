export interface ApiResponse<T = unknown> {
  success: boolean;
  data?: T;
  error?: string;
}

export interface DependencyStatus {
  status: string;
  detail?: string | null;
}

export interface KnowledgeBaseStatus {
  ready: boolean;
  indexing: boolean;
  progress: number;
  documents_indexed: number;
  total_documents: number;
  skipped_documents: number;
  message: string;
}

export interface HealthResponse {
  status: string;
  service: string;
  timestamp: string;
  backend: DependencyStatus;
  postgres: DependencyStatus;
  faiss: DependencyStatus;
  nvidia: DependencyStatus;
  knowledge_base: KnowledgeBaseStatus;
}

export interface ConsultationResponse {
  legal_domain: string;
  issue_summary: string;
  retrieved_summary: string;
  applicable_acts: string[];
  relevant_sections: string[];
  constitutional_articles: string[];
  explanation: string;
  call_to_action: string;
  evidence_required: string[];
  authorities: string[];
  next_steps: string[];
  disclaimer: string;
}

export interface ChatMessageShape {
  id: string;
  role: 'user' | 'assistant';
  content: string;
}

export interface UploadResult {
  document_id: number;
  title: string;
  filename: string;
  source: string;
  chunks_indexed: number;
  processing_time?: string;
}

export interface DocumentSummary {
  document_id: number;
  title: string;
  executive_summary: string;
  parties: string[];
  key_clauses: string[];
  financial_obligations: string[];
  deadlines: string[];
  termination_clauses: string[];
  confidentiality: string[];
  arbitration: string[];
  liability: string[];
  risks: string[];
}

export interface CaseBriefResult {
  case_summary: string;
  timeline: string[];
  facts: string[];
  applicable_laws: string[];
  relevant_sections: string[];
  relevant_constitutional_articles: string[];
  evidence_checklist: string[];
  suggested_questions_for_lawyer: string[];
  pdf_base64?: string;
}
