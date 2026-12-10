import { useEffect, useState, type FormEvent } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { getTicket, classifyTicket, correctClassification, requestAnalysis } from "../api/tickets";
import type { Ticket, Decision, TicketCategory, ImpactLevel, UrgencyLevel, AnalyzeResponse } from "../types";
import { CATEGORY_LABELS } from "../types";
import PriorityBadge from "../components/PriorityBadge";
import { useAuth } from "../contexts/AuthContext";
import axios from "axios";

const IMPACT_OPTIONS: { value: ImpactLevel; label: string }[] = [
  { value: "alto", label: "Alto" },
  { value: "medio", label: "Medio" },
  { value: "bajo", label: "Bajo" },
  { value: "desconocido", label: "Desconocido" },
];

const URGENCY_OPTIONS: { value: UrgencyLevel; label: string }[] = [
  { value: "alta", label: "Alta" },
  { value: "media", label: "Media" },
  { value: "baja", label: "Baja" },
  { value: "desconocido", label: "Desconocida" },
];

export default function ClassificationPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { user } = useAuth();
  const [ticket, setTicket] = useState<Ticket | null>(null);
  const [category, setCategory] = useState<TicketCategory>("otros");
  const [impact, setImpact] = useState<ImpactLevel>("desconocido");
  const [urgency, setUrgency] = useState<UrgencyLevel>("desconocido");
  const [summary, setSummary] = useState("");
  const [initialResponse, setInitialResponse] = useState("");
  const [note, setNote] = useState("");
  const [reason, setReason] = useState("");
  const [decision, setDecision] = useState<Decision | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [ticketLoading, setTicketLoading] = useState(true);
  const [startTime] = useState<string>(new Date().toISOString());
  const [aiResult, setAiResult] = useState<AnalyzeResponse | null>(null);
  const [aiLoading, setAiLoading] = useState(false);
  const [aiError, setAiError] = useState("");
  const isCorrection = ticket?.status === "clasificado";
  const canUseAI = user && ["tecnico", "supervisor", "administrador"].includes(user.role);

  useEffect(() => {
    if (!id) return;
    getTicket(id).then(setTicket).catch(() => setError("No se pudo cargar el ticket.")).finally(() => setTicketLoading(false));
  }, [id]);

  async function handleAnalyze() {
    if (!id) return;
    setAiError("");
    setAiLoading(true);
    try {
      const result = await requestAnalysis(id);
      setAiResult(result);
    } catch (err) {
      if (axios.isAxiosError(err) && err.response?.data?.detail) {
        setAiError(String(err.response.data.detail));
      } else {
        setAiError("Error al solicitar análisis IA. Puede clasificar manualmente.");
      }
    } finally {
      setAiLoading(false);
    }
  }

  function applyAISuggestion() {
    if (!aiResult?.analysis) return;
    const a = aiResult.analysis;
    // Explicit user action required — never auto-apply
    if (a.parsed_categoria && Object.keys(CATEGORY_LABELS).includes(a.parsed_categoria)) {
      setCategory(a.parsed_categoria as TicketCategory);
    }
    if (a.parsed_impacto) setImpact(a.parsed_impacto as ImpactLevel);
    if (a.parsed_urgencia) setUrgency(a.parsed_urgencia as UrgencyLevel);
    if (a.parsed_resumen) setSummary(a.parsed_resumen);
    if (a.parsed_respuesta) setInitialResponse(a.parsed_respuesta);
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (!id) return;
    setError("");
    setLoading(true);
    try {
      let result: Decision;
      if (isCorrection) {
        result = await correctClassification(id, { category, impact, urgency, summary, initial_response: initialResponse, note: note || undefined, reason });
      } else {
        result = await classifyTicket(id, { category, impact, urgency, summary, initial_response: initialResponse, note: note || undefined, session_id: `manual-${Date.now()}`, measured_start: startTime });
      }
      setDecision(result);
    } catch (err) {
      if (axios.isAxiosError(err) && err.response?.data?.detail) {
        setError(String(err.response.data.detail));
      } else {
        setError("Error al guardar la clasificación.");
      }
    } finally {
      setLoading(false);
    }
  }

  if (ticketLoading) return <p>Cargando...</p>;
  if (!ticket && !error) return null;

  if (decision) {
    return (
      <div style={{ maxWidth: 650 }}>
        <div style={{ background: "#e8f5e9", padding: "1.5rem", borderRadius: 4, boxShadow: "0 1px 3px rgba(0,0,0,0.1)", marginBottom: "1rem" }}>
          <h3 style={{ color: "#2e7d32", marginTop: 0 }}>✓ Clasificación guardada</h3>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "0.75rem", fontSize: "0.9rem" }}>
            <div><strong>Categoría:</strong> {CATEGORY_LABELS[decision.category]}</div>
            <div><strong>Impacto:</strong> {decision.impact}</div>
            <div><strong>Urgencia:</strong> {decision.urgency}</div>
            <div><strong>Prioridad calculada:</strong> <PriorityBadge priority={decision.calculated_priority} /></div>
          </div>
          <p style={{ fontSize: "0.85rem", color: "#555", marginTop: "1rem", marginBottom: 0 }}>
            Prioridad calculada automáticamente por el sistema según la matriz de impacto/urgencia. No puede ser modificada manualmente.
          </p>
        </div>
        <button onClick={() => navigate(`/tickets/${id}`)} style={{ background: "#1a237e", color: "#fff", padding: "0.6rem 1.5rem", border: "none", borderRadius: 4, cursor: "pointer", fontSize: "0.95rem" }}>
          Ver detalle del ticket
        </button>
      </div>
    );
  }

  return (
    <div style={{ maxWidth: 650 }}>
      <button onClick={() => navigate(-1)} style={{ background: "none", border: "none", color: "#1a237e", cursor: "pointer", fontSize: "0.9rem", padding: 0, marginBottom: 8 }}>
        ← Volver
      </button>
      <h2>{isCorrection ? "Corregir clasificación" : "Clasificar ticket"}</h2>

      {ticket && (
        <div style={{ background: "#e8eaf6", padding: "1rem", borderRadius: 4, marginBottom: "1rem", fontSize: "0.9rem" }}>
          <strong>{ticket.title}</strong>
          <p style={{ margin: "0.5rem 0 0", color: "#555", whiteSpace: "pre-wrap" }}>{ticket.description}</p>
        </div>
      )}

      {/* Sprint 2: LLM Analysis button — only for authorized roles */}
      {canUseAI && !isCorrection && (
        <div style={{ marginBottom: "1rem" }}>
          <button type="button" onClick={handleAnalyze} disabled={aiLoading}
            style={{ padding: "0.5rem 1.2rem", background: "#283593", color: "#fff", border: "none", borderRadius: 4, cursor: aiLoading ? "wait" : "pointer", fontSize: "0.9rem", marginRight: "0.5rem" }}>
            {aiLoading ? "Analizando..." : "🤖 Analizar con IA"}
          </button>
          <span style={{ fontSize: "0.8rem", color: "#666" }}>Sugerencia del asistente — revisión humana obligatoria</span>
        </div>
      )}

      {aiError && (
        <div style={{ background: "#fff3e0", color: "#e65100", padding: "0.75rem", borderRadius: 4, marginBottom: "1rem", fontSize: "0.9rem" }}>
          ⚠️ {aiError} — <strong>Modo manual activo</strong>
        </div>
      )}

      {/* LLM Suggestion display */}
      {aiResult && (
        <div style={{ background: aiResult.mode === "manual" ? "#fff8e1" : "#e3f2fd", border: `1px solid ${aiResult.mode === "manual" ? "#ffb300" : "#1565c0"}`, padding: "1rem", borderRadius: 4, marginBottom: "1rem", fontSize: "0.9rem" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "0.5rem" }}>
            <strong style={{ color: aiResult.mode === "manual" ? "#e65100" : "#1565c0" }}>
              {aiResult.mode === "manual" ? "⚠️ Modo manual activo" : aiResult.mode === "mock" ? "🔵 Sugerencia IA (modo demo)" : "🤖 Sugerencia del asistente IA"}
            </strong>
            <span style={{ background: "#c62828", color: "#fff", padding: "2px 8px", borderRadius: 10, fontSize: "0.75rem", fontWeight: 700 }}>
              REVISIÓN HUMANA OBLIGATORIA
            </span>
          </div>
          {aiResult.reason && <p style={{ margin: "0 0 0.5rem", color: "#666" }}>{aiResult.reason}</p>}
          {aiResult.analysis && aiResult.analysis.is_valid_json && (
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "0.5rem" }}>
              <div><strong>Categoría sugerida:</strong> {aiResult.analysis.parsed_categoria || "—"}</div>
              <div><strong>Impacto sugerido:</strong> {aiResult.analysis.parsed_impacto || "—"}</div>
              <div><strong>Urgencia sugerida:</strong> {aiResult.analysis.parsed_urgencia || "—"}</div>
              <div><strong>Modelo:</strong> {aiResult.analysis.model_id}</div>
              {aiResult.analysis.parsed_resumen && <div style={{ gridColumn: "1/-1" }}><strong>Resumen:</strong> {aiResult.analysis.parsed_resumen}</div>}
              {aiResult.analysis.parsed_justificacion && <div style={{ gridColumn: "1/-1" }}><strong>Justificación:</strong> {aiResult.analysis.parsed_justificacion}</div>}
              {aiResult.analysis.parsed_informacion_insuficiente && (
                <div style={{ gridColumn: "1/-1", color: "#e65100" }}>⚠️ Información insuficiente: {aiResult.analysis.parsed_datos_faltantes}</div>
              )}
            </div>
          )}
          {aiResult.analysis && aiResult.analysis.is_valid_json && (
            <button type="button" onClick={applyAISuggestion}
              style={{ marginTop: "0.75rem", padding: "0.4rem 1rem", background: "#1565c0", color: "#fff", border: "none", borderRadius: 4, cursor: "pointer", fontSize: "0.85rem" }}>
              Aplicar sugerencia (puede modificarla)
            </button>
          )}
        </div>
      )}

      {error && (
        <div style={{ background: "#ffebee", color: "#c62828", padding: "0.75rem", borderRadius: 4, marginBottom: "1rem" }}>{error}</div>
      )}

      <form onSubmit={handleSubmit} style={{ background: "#fff", padding: "1.5rem", borderRadius: 4, boxShadow: "0 1px 3px rgba(0,0,0,0.1)" }}>
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1rem", marginBottom: "1rem" }}>
          <div>
            <label style={{ display: "block", marginBottom: 4, fontWeight: 600, fontSize: "0.9rem" }}>Categoría</label>
            <select value={category} onChange={(e) => setCategory(e.target.value as TicketCategory)} style={{ width: "100%", padding: "0.5rem", border: "1px solid #ccc", borderRadius: 4 }}>
              {(Object.entries(CATEGORY_LABELS) as [TicketCategory, string][]).map(([k, v]) => (
                <option key={k} value={k}>{v}</option>
              ))}
            </select>
          </div>
          <div>
            <label style={{ display: "block", marginBottom: 4, fontWeight: 600, fontSize: "0.9rem" }}>Impacto</label>
            <select value={impact} onChange={(e) => setImpact(e.target.value as ImpactLevel)} style={{ width: "100%", padding: "0.5rem", border: "1px solid #ccc", borderRadius: 4 }}>
              {IMPACT_OPTIONS.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
            </select>
          </div>
          <div>
            <label style={{ display: "block", marginBottom: 4, fontWeight: 600, fontSize: "0.9rem" }}>Urgencia</label>
            <select value={urgency} onChange={(e) => setUrgency(e.target.value as UrgencyLevel)} style={{ width: "100%", padding: "0.5rem", border: "1px solid #ccc", borderRadius: 4 }}>
              {URGENCY_OPTIONS.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
            </select>
          </div>
          <div style={{ display: "flex", alignItems: "flex-end", padding: "0 0 0.5rem" }}>
            <div style={{ background: "#e8eaf6", padding: "0.5rem 1rem", borderRadius: 4, fontSize: "0.85rem" }}>
              <strong>Prioridad:</strong> se mostrará al confirmar
            </div>
          </div>
        </div>

        <div style={{ marginBottom: "1rem" }}>
          <label style={{ display: "block", marginBottom: 4, fontWeight: 600, fontSize: "0.9rem" }}>Resumen del problema <span style={{ color: "#c62828" }}>*</span></label>
          <textarea value={summary} onChange={(e) => setSummary(e.target.value)} required rows={3}
            style={{ width: "100%", padding: "0.5rem", border: "1px solid #ccc", borderRadius: 4, boxSizing: "border-box", resize: "vertical" }} />
        </div>

        <div style={{ marginBottom: "1rem" }}>
          <label style={{ display: "block", marginBottom: 4, fontWeight: 600, fontSize: "0.9rem" }}>Respuesta inicial <span style={{ color: "#c62828" }}>*</span></label>
          <textarea value={initialResponse} onChange={(e) => setInitialResponse(e.target.value)} required rows={4}
            style={{ width: "100%", padding: "0.5rem", border: "1px solid #ccc", borderRadius: 4, boxSizing: "border-box", resize: "vertical" }} />
        </div>

        <div style={{ marginBottom: "1rem" }}>
          <label style={{ display: "block", marginBottom: 4, fontWeight: 600, fontSize: "0.9rem" }}>Nota interna (opcional)</label>
          <textarea value={note} onChange={(e) => setNote(e.target.value)} rows={2}
            style={{ width: "100%", padding: "0.5rem", border: "1px solid #ccc", borderRadius: 4, boxSizing: "border-box", resize: "vertical" }} />
        </div>

        {isCorrection && (
          <div style={{ marginBottom: "1rem" }}>
            <label style={{ display: "block", marginBottom: 4, fontWeight: 600, fontSize: "0.9rem" }}>Motivo de corrección <span style={{ color: "#c62828" }}>*</span></label>
            <input value={reason} onChange={(e) => setReason(e.target.value)} required
              style={{ width: "100%", padding: "0.5rem", border: "1px solid #ccc", borderRadius: 4, boxSizing: "border-box" }}
              placeholder="Explica por qué se corrige la clasificación" />
          </div>
        )}

        <div style={{ display: "flex", gap: "1rem" }}>
          <button type="submit" disabled={loading}
            style={{ padding: "0.6rem 1.5rem", background: "#1a237e", color: "#fff", border: "none", borderRadius: 4, cursor: loading ? "wait" : "pointer", fontSize: "0.95rem" }}>
            {loading ? "Guardando..." : isCorrection ? "Guardar corrección" : "Confirmar clasificación"}
          </button>
          <button type="button" onClick={() => navigate(-1)}
            style={{ padding: "0.6rem 1.5rem", background: "#fff", color: "#333", border: "1px solid #ccc", borderRadius: 4, cursor: "pointer", fontSize: "0.95rem" }}>
            Cancelar
          </button>
        </div>
      </form>
    </div>
  );
}
