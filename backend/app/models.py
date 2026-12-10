import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    Column, String, Boolean, DateTime, Float,
    ForeignKey, Enum as SAEnum, Text
)
from sqlalchemy.orm import relationship
from .database import Base


def utcnow():
    return datetime.now(timezone.utc)


def new_uuid():
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=new_uuid)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=False)
    role = Column(SAEnum("solicitante", "tecnico", "supervisor", "administrador", name="user_role"), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    tickets = relationship("Ticket", back_populates="author", foreign_keys="Ticket.author_id")
    decisions = relationship("HumanDecision", back_populates="reviewer")
    history_entries = relationship("DecisionHistory", back_populates="actor")



class Ticket(Base):
    __tablename__ = "tickets"

    id = Column(String, primary_key=True, default=new_uuid)
    author_id = Column(String, ForeignKey("users.id"), nullable=False)
    title = Column(String(150), nullable=False)
    description = Column(Text, nullable=False)
    status = Column(
        SAEnum("recibido", "en_revision", "pendiente_informacion", "clasificado", name="ticket_status"),
        default="recibido",
        nullable=False,
    )
    mode = Column(String(50), default="manual", nullable=False)
    is_auto_classified = Column(Boolean, default=False, nullable=False)
    auto_classification_action = Column(String(50), nullable=True)  # auto_classified|needs_info|escalate_tecnico|manual_fallback
    reanalysis_count = Column(Float, default=0, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    author = relationship("User", back_populates="tickets", foreign_keys=[author_id])
    decisions = relationship("HumanDecision", back_populates="ticket", cascade="all, delete-orphan")
    history = relationship("DecisionHistory", back_populates="ticket", cascade="all, delete-orphan")
    ai_analyses = relationship("AIAnalysis", back_populates="ticket", cascade="all, delete-orphan")
    info_requests = relationship("InfoRequest", back_populates="ticket", cascade="all, delete-orphan")


class HumanDecision(Base):
    __tablename__ = "human_decisions"

    id = Column(String, primary_key=True, default=new_uuid)
    ticket_id = Column(String, ForeignKey("tickets.id"), nullable=False)
    reviewer_id = Column(String, ForeignKey("users.id"), nullable=False)
    category = Column(
        SAEnum(
            "accesos_autenticacion",
            "conectividad_redes",
            "hardware",
            "software_aplicaciones",
            "sistemas_corporativos",
            "correo_electronico",
            "seguridad_informatica",
            "impresion_perifericos",
            "otros",
            name="ticket_category",
        ),
        nullable=False,
    )
    impact = Column(SAEnum("alto", "medio", "bajo", "desconocido", name="impact_level"), nullable=False)
    urgency = Column(SAEnum("alta", "media", "baja", "desconocido", name="urgency_level"), nullable=False)
    calculated_priority = Column(
        SAEnum("critica", "alta", "media", "baja", "pendiente_informacion", name="priority_level"),
        nullable=False,
    )
    summary = Column(Text, nullable=False)
    initial_response = Column(Text, nullable=False)
    note = Column(Text, nullable=True)
    measured_start = Column(DateTime(timezone=True), nullable=True)
    measured_end = Column(DateTime(timezone=True), nullable=True)
    duration_seconds = Column(Float, nullable=True)
    session_id = Column(String(255), nullable=True)
    is_valid = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    ticket = relationship("Ticket", back_populates="decisions")
    reviewer = relationship("User", back_populates="decisions")


class DecisionHistory(Base):
    __tablename__ = "decision_history"

    id = Column(String, primary_key=True, default=new_uuid)
    ticket_id = Column(String, ForeignKey("tickets.id"), nullable=False)
    actor_id = Column(String, ForeignKey("users.id"), nullable=False)
    action = Column(String(100), nullable=False)
    field_changed = Column(String(100), nullable=True)
    old_value = Column(Text, nullable=True)
    new_value = Column(Text, nullable=True)
    reason = Column(Text, nullable=True)
    timestamp = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    ticket = relationship("Ticket", back_populates="history")
    actor = relationship("User", back_populates="history_entries")


class AIAnalysis(Base):
    __tablename__ = "ai_analyses"

    id = Column(String, primary_key=True, default=new_uuid)
    ticket_id = Column(String, ForeignKey("tickets.id"), nullable=False)
    model_id = Column(String(100), nullable=False)
    prompt_version = Column(String(50), nullable=False)
    raw_response = Column(Text, nullable=True)
    parsed_categoria = Column(String(100), nullable=True)
    parsed_impacto = Column(String(50), nullable=True)
    parsed_urgencia = Column(String(50), nullable=True)
    parsed_resumen = Column(Text, nullable=True)
    parsed_respuesta = Column(Text, nullable=True)
    parsed_confianza = Column(String(20), nullable=True)
    parsed_justificacion = Column(Text, nullable=True)
    parsed_requiere_revision = Column(Boolean, nullable=True)
    parsed_informacion_insuficiente = Column(Boolean, nullable=True)
    parsed_datos_faltantes = Column(Text, nullable=True)
    is_valid_json = Column(Boolean, default=False, nullable=False)
    latency_ms = Column(Float, nullable=True)
    tokens_input = Column(Float, nullable=True)
    tokens_output = Column(Float, nullable=True)
    cost_clp_estimate = Column(Float, nullable=True)
    error_message = Column(Text, nullable=True)
    attempts = Column(Float, default=1, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    ticket = relationship("Ticket", back_populates="ai_analyses")


class APILog(Base):
    __tablename__ = "api_logs"

    id = Column(String, primary_key=True, default=new_uuid)
    endpoint = Column(String(200), nullable=False)
    model_id = Column(String(100), nullable=True)
    prompt_version = Column(String(50), nullable=True)
    tokens_input = Column(Float, nullable=True)
    tokens_output = Column(Float, nullable=True)
    latency_ms = Column(Float, nullable=True)
    cost_clp_estimate = Column(Float, nullable=True)
    success = Column(Boolean, nullable=False)
    error_code = Column(String(50), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class InfoRequest(Base):
    """Solicitud de información adicional al solicitante cuando el ticket es ambiguo."""
    __tablename__ = "info_requests"

    id = Column(String, primary_key=True, default=new_uuid)
    ticket_id = Column(String, ForeignKey("tickets.id"), nullable=False)
    preguntas = Column(Text, nullable=False)  # JSON array of strings
    respuesta_solicitante = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    answered_at = Column(DateTime(timezone=True), nullable=True)

    ticket = relationship("Ticket", back_populates="info_requests")


class DatasetValidation(Base):
    """Human validation record for each reference-labelled dataset ticket.
    Supports dual-reviewer flow: first reviewer sets primary fields,
    second reviewer sets second_reviewer_* fields. Status becomes
    'consensuado' when both agree, 'desacuerdo' when they differ.
    """
    __tablename__ = "dataset_validations"

    id = Column(String, primary_key=True, default=new_uuid)
    ticket_ref_id = Column(String(100), nullable=False, index=True)
    dataset_type = Column(String(50), nullable=False, default="evaluacion")
    original_categoria = Column(String(100), nullable=False)
    original_impacto = Column(String(50), nullable=False)
    original_urgencia = Column(String(50), nullable=False)
    original_prioridad = Column(String(50), nullable=False)
    # First reviewer
    approved_categoria = Column(String(100), nullable=True)
    approved_impacto = Column(String(50), nullable=True)
    approved_urgencia = Column(String(50), nullable=True)
    approved_prioridad = Column(String(50), nullable=True)
    approved_by = Column(String(255), nullable=True)
    approved_by_email = Column(String(255), nullable=True)
    observations = Column(Text, nullable=True)
    # Second reviewer
    second_reviewer_email = Column(String(255), nullable=True)
    second_reviewer_name = Column(String(255), nullable=True)
    second_reviewer_categoria = Column(String(100), nullable=True)
    second_reviewer_impacto = Column(String(50), nullable=True)
    second_reviewer_urgencia = Column(String(50), nullable=True)
    second_reviewer_prioridad = Column(String(50), nullable=True)
    second_reviewer_observations = Column(Text, nullable=True)
    second_reviewer_verdict = Column(String(20), nullable=True)  # "aprobado" | "corregido"
    # Status: pendiente → revisado_por_uno → consensuado | desacuerdo
    status = Column(
        SAEnum("pendiente", "aprobado", "desacuerdo", "corregido", "revisado_por_uno", "consensuado", name="validation_status"),
        default="pendiente",
        nullable=False,
    )
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class DatasetFreeze(Base):
    """Records when a dataset was frozen for formal evaluation."""
    __tablename__ = "dataset_freezes"

    id = Column(String, primary_key=True, default=new_uuid)
    dataset_type = Column(String(50), nullable=False)
    frozen_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    frozen_by = Column(String(255), nullable=False)
    ticket_count = Column(Float, nullable=False)
    hash_sha256 = Column(String(64), nullable=False)


class ExperimentAssignment(Base):
    """Maps each evaluation ticket to its group (A/B) and scenario per evaluator."""
    __tablename__ = "experiment_assignments"

    id = Column(String, primary_key=True, default=new_uuid)
    ticket_ref_id = Column(String(100), nullable=False, index=True)
    grupo = Column(String(1), nullable=False)  # "A" or "B"
    cristopher_scenario = Column(String(10), nullable=False)  # "manual" or "asistido"
    benjamin_scenario = Column(String(10), nullable=False)
    assignment_version = Column(String(20), nullable=False, default="1.0")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class EvaluationSession(Base):
    """Records one human evaluation attempt (manual or assisted)."""
    __tablename__ = "evaluation_sessions"

    id = Column(String, primary_key=True, default=new_uuid)
    evaluator_name = Column(String(255), nullable=False)
    evaluator_email = Column(String(255), nullable=True)   # from authenticated user
    ticket_ref_id = Column(String(100), nullable=False, index=True)
    scenario = Column(SAEnum("A", "B", name="eval_scenario"), nullable=False)
    session_id = Column(String(255), nullable=False, unique=True)
    idempotency_key = Column(String(255), nullable=True, unique=True)  # prevent double-submit
    grupo = Column(String(1), nullable=True)   # "A" or "B"
    assignment_version = Column(String(20), nullable=True)
    dataset_version_hash = Column(String(64), nullable=True)
    start_time = Column(DateTime(timezone=True), nullable=False)
    end_time = Column(DateTime(timezone=True), nullable=True)
    duration_seconds = Column(Float, nullable=True)
    review_duration_seconds = Column(Float, nullable=True)    # Scenario B: sugerencia→confirmar
    llm_wait_duration_seconds = Column(Float, nullable=True)  # Scenario B: request→response
    categoria_seleccionada = Column(String(100), nullable=True)
    impacto_seleccionado = Column(String(50), nullable=True)
    urgencia_seleccionada = Column(String(50), nullable=True)
    prioridad_calculada = Column(String(50), nullable=True)
    resumen = Column(Text, nullable=True)
    respuesta = Column(Text, nullable=True)
    is_valid = Column(Boolean, default=False, nullable=False)
    is_aborted = Column(Boolean, default=False, nullable=False)
    # Scenario B fields
    llm_latency_ms = Column(Float, nullable=True)
    llm_tokens_in = Column(Float, nullable=True)
    llm_tokens_out = Column(Float, nullable=True)
    llm_cost_clp = Column(Float, nullable=True)
    llm_categoria_sugerida = Column(String(100), nullable=True)
    llm_impacto_sugerido = Column(String(50), nullable=True)
    llm_urgencia_sugerida = Column(String(50), nullable=True)
    correcciones_realizadas = Column(Text, nullable=True)  # JSON array
    utilidad_respuesta = Column(Float, nullable=True)  # 1-5
    analysis_id = Column(String, ForeignKey("ai_analyses.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
