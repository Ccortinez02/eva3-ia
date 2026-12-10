from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, field_validator, model_validator
from enum import Enum


class UserRole(str, Enum):
    solicitante = "solicitante"
    tecnico = "tecnico"
    supervisor = "supervisor"
    administrador = "administrador"


class TicketStatus(str, Enum):
    recibido = "recibido"
    en_revision = "en_revision"
    pendiente_informacion = "pendiente_informacion"
    clasificado = "clasificado"


class TicketCategory(str, Enum):
    accesos_autenticacion = "accesos_autenticacion"
    conectividad_redes = "conectividad_redes"
    hardware = "hardware"
    software_aplicaciones = "software_aplicaciones"
    sistemas_corporativos = "sistemas_corporativos"
    correo_electronico = "correo_electronico"
    seguridad_informatica = "seguridad_informatica"
    impresion_perifericos = "impresion_perifericos"
    otros = "otros"


class ImpactLevel(str, Enum):
    alto = "alto"
    medio = "medio"
    bajo = "bajo"
    desconocido = "desconocido"


class UrgencyLevel(str, Enum):
    alta = "alta"
    media = "media"
    baja = "baja"
    desconocido = "desconocido"


class PriorityLevel(str, Enum):
    critica = "critica"
    alta = "alta"
    media = "media"
    baja = "baja"
    pendiente_informacion = "pendiente_informacion"


# --- Auth ---

class LoginRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: "UserOut"


class UserOut(BaseModel):
    id: str
    email: str
    full_name: str
    role: UserRole
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Tickets ---

class TicketCreate(BaseModel):
    title: str
    description: str

    @field_validator("title")
    @classmethod
    def validate_title(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("El título no puede estar vacío")
        if len(v) > 150:
            raise ValueError("El título no puede superar 150 caracteres")
        return v

    @field_validator("description")
    @classmethod
    def validate_description(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("La descripción no puede estar vacía")
        if len(v) > 2000:
            raise ValueError("La descripción no puede superar 2000 caracteres")
        return v


class TicketOut(BaseModel):
    id: str
    author_id: str
    title: str
    description: str
    status: TicketStatus
    mode: str
    is_auto_classified: bool = False
    auto_classification_action: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    author: Optional[UserOut] = None

    model_config = {"from_attributes": True}


class TicketListOut(BaseModel):
    items: list[TicketOut]
    total: int
    page: int
    page_size: int


# --- Reviews ---

class ReviewCreate(BaseModel):
    category: TicketCategory
    impact: ImpactLevel
    urgency: UrgencyLevel
    summary: str
    initial_response: str
    note: Optional[str] = None
    session_id: Optional[str] = None
    measured_start: Optional[datetime] = None
    analysis_id: Optional[str] = None

    @field_validator("summary")
    @classmethod
    def validate_summary(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("El resumen no puede estar vacío")
        return v

    @field_validator("initial_response")
    @classmethod
    def validate_response(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("La respuesta inicial no puede estar vacía")
        return v


class ReviewUpdate(BaseModel):
    category: Optional[TicketCategory] = None
    impact: Optional[ImpactLevel] = None
    urgency: Optional[UrgencyLevel] = None
    summary: Optional[str] = None
    initial_response: Optional[str] = None
    note: Optional[str] = None
    reason: str

    @field_validator("reason")
    @classmethod
    def validate_reason(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("El motivo de corrección es obligatorio")
        return v


class DecisionOut(BaseModel):
    id: str
    ticket_id: str
    reviewer_id: str
    category: TicketCategory
    impact: ImpactLevel
    urgency: UrgencyLevel
    calculated_priority: PriorityLevel
    summary: str
    initial_response: str
    note: Optional[str]
    measured_start: Optional[datetime]
    measured_end: Optional[datetime]
    duration_seconds: Optional[float]
    session_id: Optional[str]
    is_valid: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class HistoryEntryOut(BaseModel):
    id: str
    ticket_id: str
    actor_id: str
    action: str
    field_changed: Optional[str]
    old_value: Optional[str]
    new_value: Optional[str]
    reason: Optional[str]
    timestamp: datetime

    model_config = {"from_attributes": True}


# --- Timing ---

class StartClassificationRequest(BaseModel):
    session_id: Optional[str] = None
    measured_start: Optional[datetime] = None


class FinishClassificationRequest(BaseModel):
    session_id: Optional[str] = None
    measured_end: Optional[datetime] = None


# --- Metrics ---

class TimingStats(BaseModel):
    count: int
    mean: Optional[float]
    min: Optional[float]
    max: Optional[float]
    unit: str = "seconds"
    sample_size_note: str


class MetricsOut(BaseModel):
    total_tickets: int
    by_status: dict[str, int]
    by_category: dict[str, int]
    by_priority: dict[str, int]
    timing_stats: TimingStats


# --- LLM Analysis ---

class LLMSuggestionParsed(BaseModel):
    """Strict schema for LLM JSON response — extra fields forbidden."""
    categoria: str
    impacto: str
    urgencia: str
    prioridad_sugerida: str
    resumen: str
    justificacion: str
    respuesta_sugerida: str
    requiere_revision: bool = True
    informacion_insuficiente: bool = False
    datos_faltantes: str = ""

    model_config = {"extra": "forbid"}


class AIAnalysisOut(BaseModel):
    id: str
    ticket_id: str
    model_id: str
    prompt_version: str
    parsed_categoria: Optional[str]
    parsed_impacto: Optional[str]
    parsed_urgencia: Optional[str]
    parsed_resumen: Optional[str]
    parsed_respuesta: Optional[str]
    parsed_justificacion: Optional[str]
    parsed_confianza: Optional[str]
    parsed_requiere_revision: Optional[bool]
    parsed_informacion_insuficiente: Optional[bool]
    parsed_datos_faltantes: Optional[str]
    is_valid_json: bool
    latency_ms: Optional[float]
    tokens_input: Optional[float]
    tokens_output: Optional[float]
    cost_clp_estimate: Optional[float]
    error_message: Optional[str]
    attempts: float
    created_at: datetime

    model_config = {"from_attributes": True}


class AnalyzeResponse(BaseModel):
    mode: str  # "ai" | "mock" | "manual"
    reason: Optional[str] = None
    analysis: Optional[AIAnalysisOut] = None
    requires_human_review: bool = True
    prioridad_calculada: Optional[str] = None  # always from backend matrix, never from LLM
    message: str = "Sugerencia del asistente IA. Revisión humana obligatoria."


# --- Auto Classification ---

class AutoClassificationResult(BaseModel):
    action: str  # auto_classified | needs_info | escalate_tecnico | manual_fallback
    reason: str
    suggestion: Optional[dict] = None
    prioridad_calculada: str
    preguntas_solicitante: Optional[list[str]] = None
    motivo_escalamiento: Optional[str] = None
    llm_mode: str
    llm_metrics: dict


class TicketCreateResponse(BaseModel):
    ticket: TicketOut
    classification: AutoClassificationResult


class InfoRequestOut(BaseModel):
    id: str
    ticket_id: str
    preguntas: list[str]
    respuesta_solicitante: Optional[str] = None
    created_at: datetime
    answered_at: Optional[datetime] = None

    model_config = {"from_attributes": True}

    @classmethod
    def from_model(cls, obj) -> "InfoRequestOut":
        import json
        preguntas = obj.preguntas
        if isinstance(preguntas, str):
            try:
                preguntas = json.loads(preguntas)
            except Exception:
                preguntas = [preguntas]
        return cls(
            id=obj.id,
            ticket_id=obj.ticket_id,
            preguntas=preguntas,
            respuesta_solicitante=obj.respuesta_solicitante,
            created_at=obj.created_at,
            answered_at=obj.answered_at,
        )


class AddInfoRequest(BaseModel):
    informacion_adicional: str

    @field_validator("informacion_adicional")
    @classmethod
    def validate_info(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("La información no puede estar vacía")
        if len(v) > 2000:
            raise ValueError("La información no puede superar 2000 caracteres")
        return v


class ClassificationResultOut(BaseModel):
    ticket_id: str
    action: Optional[str] = None
    auto_decision: Optional[dict] = None
    ai_analysis: Optional[AIAnalysisOut] = None
    info_requests: list[InfoRequestOut] = []
    can_be_corrected_by_tecnico: bool = True
    prioridad_calculada: Optional[str] = None
    llm_mode: Optional[str] = None


# --- Operational Metrics ---

class OperationalMetricsOut(BaseModel):
    auto_classified: dict
    needs_info: dict
    escalated_tecnico: dict
    manual_fallback: dict
    corrected_after_auto: dict
    avg_auto_latency_ms: Optional[float]


class AutoEvalSummaryOut(BaseModel):
    last_run: Optional[str] = None
    accuracy_categoria: Optional[dict] = None
    accuracy_prioridad: Optional[dict] = None
    json_validos_pct: Optional[float] = None
    latencia_media_ms: Optional[float] = None
    costo_total_clp: Optional[float] = None
    nota: str = "Etiquetas de referencia revisadas por IA — no validadas por humanos"


class MetricsExtendedOut(BaseModel):
    total_tickets: int
    by_status: dict[str, int]
    by_category: dict[str, int]
    by_priority: dict[str, int]
    timing_stats: TimingStats
    operational: Optional[OperationalMetricsOut] = None
    auto_evaluation: Optional[AutoEvalSummaryOut] = None


