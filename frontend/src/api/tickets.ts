import client from "./client";
import type {
  Ticket, TicketListResponse, Decision, HistoryEntry, Metrics,
  TicketCategory, ImpactLevel, UrgencyLevel, AIAnalysis, AnalyzeResponse,
} from "../types";

export async function createTicket(title: string, description: string): Promise<Ticket> {
  const res = await client.post<Ticket>("/api/tickets", { title, description });
  return res.data;
}

export async function listTickets(params?: {
  status?: string;
  category?: string;
  page?: number;
  page_size?: number;
}): Promise<TicketListResponse> {
  const res = await client.get<TicketListResponse>("/api/tickets", { params });
  return res.data;
}

export async function getTicket(id: string): Promise<Ticket> {
  const res = await client.get<Ticket>(`/api/tickets/${id}`);
  return res.data;
}

export async function classifyTicket(
  id: string,
  data: {
    category: TicketCategory;
    impact: ImpactLevel;
    urgency: UrgencyLevel;
    summary: string;
    initial_response: string;
    note?: string;
    session_id?: string;
    measured_start?: string;
  }
): Promise<Decision> {
  const res = await client.post<Decision>(`/api/tickets/${id}/review`, data);
  return res.data;
}

export async function correctClassification(
  id: string,
  data: {
    category?: TicketCategory;
    impact?: ImpactLevel;
    urgency?: UrgencyLevel;
    summary?: string;
    initial_response?: string;
    note?: string;
    reason: string;
  }
): Promise<Decision> {
  const res = await client.put<Decision>(`/api/tickets/${id}/review`, data);
  return res.data;
}

export async function getHistory(id: string): Promise<HistoryEntry[]> {
  const res = await client.get<HistoryEntry[]>(`/api/tickets/${id}/history`);
  return res.data;
}

export async function startClassification(
  id: string,
  sessionId?: string
): Promise<Decision> {
  const res = await client.post<Decision>(`/api/tickets/${id}/start-classification`, {
    session_id: sessionId,
    measured_start: new Date().toISOString(),
  });
  return res.data;
}

export async function finishClassification(id: string): Promise<Decision> {
  const res = await client.post<Decision>(`/api/tickets/${id}/finish-classification`, {
    measured_end: new Date().toISOString(),
  });
  return res.data;
}

export async function getMetrics(): Promise<Metrics> {
  const res = await client.get<Metrics>("/api/metrics");
  return res.data;
}

export async function requestAnalysis(id: string): Promise<AnalyzeResponse> {
  const res = await client.post<AnalyzeResponse>(`/api/tickets/${id}/analyze`);
  return res.data;
}

export async function getAnalyses(id: string): Promise<AIAnalysis[]> {
  const res = await client.get<AIAnalysis[]>(`/api/tickets/${id}/analysis`);
  return res.data;
}

// --- Validation API ---
export async function listValidationTickets(): Promise<import("../types").ValidationTicket[]> {
  const res = await client.get("/api/validation/tickets");
  return res.data;
}

export async function getValidationTicket(id: string) {
  const res = await client.get(`/api/validation/tickets/${id}`);
  return res.data;
}

export async function submitValidation(id: string, body: {
  approved_categoria: string; approved_impacto: string; approved_urgencia: string;
  approved_prioridad: string; approved_by: string; observations?: string; status: string;
}) {
  const res = await client.post(`/api/validation/tickets/${id}`, body);
  return res.data;
}

export async function getValidationProgress(): Promise<import("../types").ValidationProgress> {
  const res = await client.get("/api/validation/progress");
  return res.data;
}

export async function freezeDataset(frozen_by: string) {
  const res = await client.post("/api/validation/freeze", { frozen_by });
  return res.data;
}

export async function getAuditRecommendations() {
  const res = await client.get("/api/validation/audit-recommendations");
  return res.data;
}

export async function approveBatchConsistentes(tickets: string[], approved_by: string) {
  const results = await Promise.allSettled(
    tickets.map(id =>
      client.post(`/api/validation/tickets/${id}`, {
        approved_categoria: "",  // will be filled by caller
        approved_impacto: "",
        approved_urgencia: "",
        approved_prioridad: "",
        approved_by,
        status: "aprobado",
      })
    )
  );
  return results;
}

// --- Evaluation API ---
export async function startEvaluation(ticketRefId: string, evaluatorName: string, scenario: "A" | "B") {
  const res = await client.post(`/api/evaluation/start/${ticketRefId}`, { evaluator_name: evaluatorName, scenario });
  return res.data as import("../types").EvalSession;
}

export async function finishEvaluation(ticketRefId: string, body: {
  session_id: string; categoria_seleccionada: string; impacto_seleccionado: string;
  urgencia_seleccionada: string; resumen: string; respuesta: string;
  llm_latency_ms?: number; llm_tokens_in?: number; llm_tokens_out?: number;
  llm_cost_clp?: number; llm_categoria_sugerida?: string; llm_impacto_sugerido?: string;
  llm_urgencia_sugerida?: string; correcciones_realizadas?: string[];
  utilidad_respuesta?: number; analysis_id?: string;
}) {
  const res = await client.post(`/api/evaluation/finish/${ticketRefId}`, body);
  return res.data as import("../types").EvalSession;
}

export async function abortEvaluation(ticketRefId: string, sessionId: string) {
  const res = await client.post(`/api/evaluation/abort/${ticketRefId}`, { session_id: sessionId });
  return res.data;
}

export async function getEvalSummary(): Promise<import("../types").EvalSummary> {
  const res = await client.get("/api/evaluation/summary");
  return res.data;
}

export async function listResults(): Promise<{ results: ResultFileMeta[]; count: number }> {
  const res = await client.get<{ results: ResultFileMeta[]; count: number }>("/api/results");
  return res.data;
}

export async function getComparison(fileA?: string, fileB?: string): Promise<ComparisonReport> {
  const params: Record<string, string> = {};
  if (fileA) params["file_a"] = fileA;
  if (fileB) params["file_b"] = fileB;
  const res = await client.get<ComparisonReport>("/api/results/compare", { params });
  return res.data;
}

export interface ResultFileMeta {
  filename: string;
  scenario: string;
  size_bytes: number;
  modified_at: number;
}

export interface ComparisonReport {
  file_a: string;
  file_b: string;
  scenario_a: ScenarioSummary;
  scenario_b: ScenarioSummary;
  comparison_rows: ComparisonRow[];
  derived: { time_reduction: number | null; error_rate_a: number | null; error_rate_b: number | null };
  meta_targets: Record<string, number>;
  caveat: string;
}

export interface ScenarioSummary {
  total_tickets: number;
  clasificados: number;
  abstenciones: number;
  fallos: number;
  categoria_accuracy: number | null;
  prioridad_accuracy: number | null;
  categoria_macro_f1: number | null;
  latency_mean_ms: number | null;
  mock_mode?: boolean;
  llm_configured?: boolean;
  etiquetas_validadas: boolean;
  timestamp: string;
}

export interface ComparisonRow {
  metric: string;
  scenario_a: number | null;
  scenario_b: number | null;
  delta: number | null;
}
