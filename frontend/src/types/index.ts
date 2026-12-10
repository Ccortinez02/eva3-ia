export type UserRole = "solicitante" | "tecnico" | "supervisor" | "administrador";

export type TicketStatus = "recibido" | "en_revision" | "pendiente_informacion" | "clasificado";

export type TicketCategory =
  | "accesos_autenticacion"
  | "conectividad_redes"
  | "hardware"
  | "software_aplicaciones"
  | "sistemas_corporativos"
  | "correo_electronico"
  | "seguridad_informatica"
  | "impresion_perifericos"
  | "otros";

export type ImpactLevel = "alto" | "medio" | "bajo" | "desconocido";
export type UrgencyLevel = "alta" | "media" | "baja" | "desconocido";
export type PriorityLevel = "critica" | "alta" | "media" | "baja" | "pendiente_informacion";

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
}

export interface Ticket {
  id: string;
  author_id: string;
  title: string;
  description: string;
  status: TicketStatus;
  mode: string;
  created_at: string;
  updated_at: string;
  author?: User;
}

export interface TicketListResponse {
  items: Ticket[];
  total: number;
  page: number;
  page_size: number;
}

export interface Decision {
  id: string;
  ticket_id: string;
  reviewer_id: string;
  category: TicketCategory;
  impact: ImpactLevel;
  urgency: UrgencyLevel;
  calculated_priority: PriorityLevel;
  summary: string;
  initial_response: string;
  note?: string;
  measured_start?: string;
  measured_end?: string;
  duration_seconds?: number;
  session_id?: string;
  is_valid: boolean;
  created_at: string;
}

export interface HistoryEntry {
  id: string;
  ticket_id: string;
  actor_id: string;
  action: string;
  field_changed?: string;
  old_value?: string;
  new_value?: string;
  reason?: string;
  timestamp: string;
}

export interface TimingStats {
  count: number;
  mean?: number;
  min?: number;
  max?: number;
  unit: string;
  sample_size_note: string;
}

export interface Metrics {
  total_tickets: number;
  by_status: Record<string, number>;
  by_category: Record<string, number>;
  by_priority: Record<string, number>;
  timing_stats: TimingStats;
}

export const CATEGORY_LABELS: Record<TicketCategory, string> = {
  accesos_autenticacion: "Accesos y autenticación",
  conectividad_redes: "Conectividad y redes",
  hardware: "Hardware",
  software_aplicaciones: "Software y aplicaciones",
  sistemas_corporativos: "Sistemas corporativos",
  correo_electronico: "Correo electrónico",
  seguridad_informatica: "Seguridad informática",
  impresion_perifericos: "Impresión y periféricos",
  otros: "Otros",
};

export const STATUS_LABELS: Record<TicketStatus, string> = {
  recibido: "Recibido",
  en_revision: "En revisión",
  pendiente_informacion: "Pendiente de información",
  clasificado: "Clasificado",
};

export const PRIORITY_LABELS: Record<PriorityLevel, string> = {
  critica: "Crítica",
  alta: "Alta",
  media: "Media",
  baja: "Baja",
  pendiente_informacion: "Pendiente de información",
};

// Sprint 2 — LLM Analysis types

export interface AIAnalysis {
  id: string;
  ticket_id: string;
  model_id: string;
  prompt_version: string;
  parsed_categoria?: string;
  parsed_impacto?: string;
  parsed_urgencia?: string;
  parsed_resumen?: string;
  parsed_respuesta?: string;
  parsed_justificacion?: string;
  parsed_confianza?: string;
  parsed_requiere_revision?: boolean;
  parsed_informacion_insuficiente?: boolean;
  parsed_datos_faltantes?: string;
  is_valid_json: boolean;
  latency_ms?: number;
  tokens_input?: number;
  tokens_output?: number;
  cost_clp_estimate?: number;
  error_message?: string;
  attempts: number;
  created_at: string;
}

export interface AnalyzeResponse {
  mode: "ai" | "mock" | "manual";
  reason?: string;
  analysis?: AIAnalysis;
  requires_human_review: boolean;
  prioridad_calculada?: string;
  message: string;
}

// Validation types
export interface ValidationTicket {
  id: string;
  titulo: string;
  descripcion: string;
  tipo: string;
  original_categoria: string;
  original_impacto: string;
  original_urgencia: string;
  original_prioridad: string;
  validation_status: "pendiente" | "aprobado" | "desacuerdo" | "corregido";
  approved_by?: string;
  approved_categoria?: string;
  approved_impacto?: string;
  approved_urgencia?: string;
  approved_prioridad?: string;
  observations?: string;
}

export interface ValidationProgress {
  total: number;
  aprobados: number;
  pendientes: number;
  desacuerdos: number;
  frozen: boolean;
  frozen_at?: string;
  frozen_by?: string;
  ready_to_freeze: boolean;
}

// Evaluation session types
export interface EvalSession {
  session_id: string;
  ticket_ref_id: string;
  evaluator_name: string;
  scenario: "A" | "B";
  start_time: string;
  end_time?: string;
  duration_seconds?: number;
  is_valid: boolean;
  is_aborted: boolean;
  prioridad_calculada?: string;
  categoria_seleccionada?: string;
  warning?: string;
}

export interface EvalSummary {
  scenario_a: { count: number; mean_duration_s?: number; status: string; min_duration_s?: number; max_duration_s?: number };
  scenario_b: { count: number; mean_duration_s?: number; llm_mean_latency_ms?: number; status: string };
  note: string;
}
