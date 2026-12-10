import { useState, useEffect, useRef } from "react";
import { startEvaluation, finishEvaluation, abortEvaluation } from "../api/tickets";
import { requestAnalysis } from "../api/tickets";
import client from "../api/client";
import type { TicketCategory, ImpactLevel, UrgencyLevel, PriorityLevel } from "../types";
import { CATEGORY_LABELS, PRIORITY_LABELS } from "../types";

const CATEGORIES: TicketCategory[] = [
  "accesos_autenticacion","conectividad_redes","hardware","software_aplicaciones",
  "sistemas_corporativos","correo_electronico","seguridad_informatica","impresion_perifericos","otros",
];
const IMPACTS: ImpactLevel[] = ["alto","medio","bajo","desconocido"];
const URGENCIES: UrgencyLevel[] = ["alta","media","baja","desconocido"];

function computePriority(impact: string, urgency: string): PriorityLevel {
  if (!impact || !urgency || impact === "desconocido" || urgency === "desconocido") return "pendiente_informacion";
  const M: Record<string, PriorityLevel> = {
    "alto-baja":"media","alto-media":"alta","alto-alta":"critica",
    "medio-baja":"baja","medio-media":"media","medio-alta":"alta",
    "bajo-baja":"baja","bajo-media":"baja","bajo-alta":"media",
  };
  return M[`${impact}-${urgency}`] ?? "pendiente_informacion";
}

interface RefTicket { id: string; titulo: string; descripcion: string; tipo: string; }

interface LLMSuggestion {
  categoria?: string; impacto?: string; urgencia?: string;
  resumen?: string; respuesta?: string; justificacion?: string;
  confianza?: string; latency_ms?: number; tokens_in?: number; tokens_out?: number;
  cost_clp?: number; analysis_id?: string; mode?: string; is_mock?: boolean;
}

export default function EvaluationAssistedPage() {
  const [tickets, setTickets] = useState<RefTicket[]>([]);
  const [currentIdx, setCurrentIdx] = useState(0);
  const [evaluator, setEvaluator] = useState("");
  const [phase, setPhase] = useState<"select"|"ready"|"running"|"done">("select");
  const [sessionId, setSessionId] = useState("");
  const [elapsed, setElapsed] = useState(0);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const [form, setForm] = useState({ categoria: "" as TicketCategory, impacto: "" as ImpactLevel, urgencia: "" as UrgencyLevel, resumen: "", respuesta: "", utilidad: 3 });
  const [suggestion, setSuggestion] = useState<LLMSuggestion | null>(null);
  const [loadingLLM, setLoadingLLM] = useState(false);
  const [result, setResult] = useState<{ duration: number; prioridad: PriorityLevel } | null>(null);
  const [corrections, setCorrections] = useState<string[]>([]);
  const [msg, setMsg] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    client.get("/api/validation/tickets").then(r => setTickets(r.data)).catch(() => {});
  }, []);

  const ticket = tickets[currentIdx];

  function startTimer() {
    setElapsed(0);
    timerRef.current = setInterval(() => setElapsed(e => e + 1), 1000);
  }

  function stopTimer() {
    if (timerRef.current) { clearInterval(timerRef.current); timerRef.current = null; }
  }

  async function handleBegin() {
    if (!evaluator.trim()) { setMsg("Selecciona tu nombre."); return; }
    if (!ticket) return;
    setLoading(true);
    try {
      const s = await startEvaluation(ticket.id, evaluator, "B");
      setSessionId(s.session_id);
      setPhase("running");
      startTimer();
      setForm({ categoria: "" as TicketCategory, impacto: "" as ImpactLevel, urgencia: "" as UrgencyLevel, resumen: "", respuesta: "", utilidad: 3 });
      setSuggestion(null);
      setCorrections([]);
      setMsg("");
    } catch { setMsg("Error al iniciar sesión."); }
    finally { setLoading(false); }
  }

  async function handleRequestLLM() {
    // The ticket id here is the dataset ref id; we need to call analyze on a real ticket
    // Backend /api/tickets/{id}/analyze expects a real ticket id.
    // For the evaluation flow we call /api/tickets/{id}/analyze where id = ticket.id (which is ticket_ref_id from dataset)
    // The evaluation_routes record the analysis_id
    setLoadingLLM(true);
    setMsg("");
    try {
      const r = await requestAnalysis(ticket.id);
      if (r.analysis) {
        const a = r.analysis;
        setSuggestion({
          categoria: a.parsed_categoria,
          impacto: a.parsed_impacto,
          urgencia: a.parsed_urgencia,
          resumen: a.parsed_resumen,
          respuesta: a.parsed_respuesta,
          justificacion: a.parsed_justificacion,
          confianza: a.parsed_confianza,
          latency_ms: a.latency_ms,
          tokens_in: a.tokens_input,
          tokens_out: a.tokens_output,
          cost_clp: a.cost_clp_estimate,
          analysis_id: a.id,
          mode: r.mode,
          is_mock: r.mode === "mock",
        });
      } else {
        setMsg(`Análisis no disponible: ${r.message}`);
      }
    } catch { setMsg("Error al llamar a Gemini."); }
    finally { setLoadingLLM(false); }
  }

  function applySuggestion() {
    if (!suggestion) return;
    const before = { ...form };
    if (suggestion.categoria) setForm(f => ({ ...f, categoria: suggestion.categoria as TicketCategory }));
    if (suggestion.impacto) setForm(f => ({ ...f, impacto: suggestion.impacto as ImpactLevel }));
    if (suggestion.urgencia) setForm(f => ({ ...f, urgencia: suggestion.urgencia as UrgencyLevel }));
    if (suggestion.resumen) setForm(f => ({ ...f, resumen: suggestion.resumen! }));
    if (suggestion.respuesta) setForm(f => ({ ...f, respuesta: suggestion.respuesta! }));
    // Track if any fields differ from suggestion (corrections)
    const diffs: string[] = [];
    if (before.categoria && before.categoria !== suggestion.categoria) diffs.push(`categoria: ${before.categoria}→${suggestion.categoria}`);
    if (diffs.length) setCorrections(c => [...c, ...diffs]);
  }

  function trackCorrection(field: string, oldVal: string, newVal: string) {
    if (suggestion && oldVal && newVal && oldVal !== newVal) {
      setCorrections(c => [...c, `${field}: ${oldVal}→${newVal}`]);
    }
  }

  async function handleConfirm(e: React.FormEvent) {
    e.preventDefault();
    if (!form.categoria || !form.impacto || !form.urgencia) { setMsg("Completa todos los campos."); return; }
    if (!form.resumen.trim() || !form.respuesta.trim()) { setMsg("Escribe resumen y respuesta."); return; }
    setLoading(true);
    try {
      const s = await finishEvaluation(ticket.id, {
        session_id: sessionId,
        categoria_seleccionada: form.categoria,
        impacto_seleccionado: form.impacto,
        urgencia_seleccionada: form.urgencia,
        resumen: form.resumen,
        respuesta: form.respuesta,
        llm_latency_ms: suggestion?.latency_ms,
        llm_tokens_in: suggestion?.tokens_in,
        llm_tokens_out: suggestion?.tokens_out,
        llm_cost_clp: suggestion?.cost_clp,
        llm_categoria_sugerida: suggestion?.categoria,
        llm_impacto_sugerido: suggestion?.impacto,
        llm_urgencia_sugerida: suggestion?.urgencia,
        correcciones_realizadas: corrections,
        utilidad_respuesta: form.utilidad,
        analysis_id: suggestion?.analysis_id,
      });
      stopTimer();
      setResult({ duration: s.duration_seconds ?? 0, prioridad: (s.prioridad_calculada as PriorityLevel) ?? "pendiente_informacion" });
      setPhase("done");
    } catch { setMsg("Error al guardar."); }
    finally { setLoading(false); }
  }

  async function handleAbort() {
    if (!sessionId) return;
    await abortEvaluation(ticket.id, sessionId).catch(() => {});
    stopTimer();
    setPhase("ready");
    setMsg("Sesión abandonada.");
  }

  function handleNext() {
    setCurrentIdx(i => Math.min(i + 1, tickets.length - 1));
    setPhase("ready");
    setResult(null);
    setSuggestion(null);
    setMsg("");
    setCorrections([]);
  }

  const fmt = (s: number) => `${Math.floor(s/60).toString().padStart(2,"0")}:${(s%60).toString().padStart(2,"0")}`;

  return (
    <div>
      <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 16 }}>
        <h2 style={{ margin: 0 }}>Evaluación Asistida — Escenario B</h2>
        <span style={{ background: "#6a1b9a", color: "#fff", borderRadius: 12, padding: "0.2rem 0.75rem", fontSize: "0.8rem" }}>
          🟣 Asistida por Gemini
        </span>
      </div>

      {tickets.length === 0 && <p style={{ color: "#888" }}>Cargando tickets... (requiere rol supervisor o administrador)</p>}

      {tickets.length > 0 && (
        <>
          <div style={{ color: "#555", marginBottom: 12, fontSize: "0.9rem" }}>
            Ticket <strong>{currentIdx + 1}</strong> de <strong>{tickets.length}</strong>
          </div>

          {phase === "select" && (
            <div style={{ background: "#fff", border: "1px solid #ddd", borderRadius: 8, padding: "1.5rem", maxWidth: 400 }}>
              <h3 style={{ margin: "0 0 12px" }}>¿Quién realiza la evaluación?</h3>
              <select value={evaluator} onChange={e => setEvaluator(e.target.value)}
                style={{ width: "100%", padding: "0.5rem", borderRadius: 4, border: "1px solid #ccc", marginBottom: 12 }}>
                <option value="">Seleccionar...</option>
                <option value="Cristopher">Cristopher</option>
                <option value="Benjamin">Benjamin</option>
                <option value="Otro">Otro</option>
              </select>
              <button onClick={() => evaluator && setPhase("ready")} disabled={!evaluator}
                style={{ background: "#6a1b9a", color: "#fff", border: "none", borderRadius: 4, padding: "0.5rem 1.5rem", cursor: "pointer" }}>
                Continuar
              </button>
            </div>
          )}

          {phase !== "select" && ticket && (
            <div style={{ display: "grid", gridTemplateColumns: suggestion ? "1fr 380px" : "1fr", gap: 16 }}>
              {/* Main form panel */}
              <div style={{ background: "#fff", border: "1px solid #ddd", borderRadius: 8, padding: "1.5rem" }}>
                <div style={{ fontFamily: "monospace", fontSize: "0.8rem", color: "#888", marginBottom: 4 }}>{ticket.id}</div>
                <h3 style={{ margin: "0 0 8px" }}>{ticket.titulo}</h3>
                <p style={{ color: "#444", whiteSpace: "pre-wrap", fontSize: "0.9rem", marginBottom: 16, borderLeft: "3px solid #6a1b9a", paddingLeft: 12 }}>
                  {ticket.descripcion}
                </p>

                {phase === "ready" && (
                  <div style={{ textAlign: "center" }}>
                    <p style={{ color: "#555", marginBottom: 16 }}>Lee el ticket. Cuando estés listo, inicia el cronómetro. Podrás solicitar sugerencia de Gemini en cualquier momento.</p>
                    <button onClick={handleBegin} disabled={loading}
                      style={{ background: "#2e7d32", color: "#fff", border: "none", borderRadius: 4, padding: "0.75rem 2rem", fontSize: "1.1rem", cursor: "pointer" }}>
                      ▶ Comenzar
                    </button>
                  </div>
                )}

                {phase === "running" && (
                  <form onSubmit={handleConfirm}>
                    <div style={{ display: "flex", alignItems: "center", gap: 16, marginBottom: 16, flexWrap: "wrap" }}>
                      <div style={{ background: "#1a237e", color: "#fff", borderRadius: 8, padding: "0.5rem 1rem", fontFamily: "monospace", fontSize: "1.5rem" }}>
                        ⏱ {fmt(elapsed)}
                      </div>
                      <span style={{ color: "#555", fontSize: "0.85rem" }}>Evaluador: <strong>{evaluator}</strong></span>
                      <button type="button" onClick={handleRequestLLM} disabled={loadingLLM}
                        style={{ background: "#6a1b9a", color: "#fff", border: "none", borderRadius: 4, padding: "0.4rem 0.9rem", cursor: "pointer", fontSize: "0.85rem" }}>
                        {loadingLLM ? "Consultando Gemini…" : "🤖 Sugerencia Gemini"}
                      </button>
                      {suggestion?.is_mock && <span style={{ fontSize: "0.75rem", color: "#e65100" }}>⚠ Modo mock</span>}
                    </div>

                    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 12, marginBottom: 12 }}>
                      {[
                        { label: "Categoría", key: "categoria", opts: CATEGORIES, labels: CATEGORY_LABELS as Record<string,string> },
                        { label: "Impacto", key: "impacto", opts: IMPACTS, labels: null },
                        { label: "Urgencia", key: "urgencia", opts: URGENCIES, labels: null },
                      ].map(({ label, key, opts, labels }) => (
                        <label key={key}>
                          <div style={{ fontSize: "0.8rem", fontWeight: 600, marginBottom: 4 }}>
                            {label} {suggestion && (suggestion as Record<string,string|undefined>)[key] && <span style={{ color: "#6a1b9a", fontSize: "0.7rem" }}>→IA: {(suggestion as Record<string,string|undefined>)[key]}</span>}
                          </div>
                          <select
                            value={(form as unknown as Record<string,string>)[key]}
                            onChange={e => {
                              const old = (form as unknown as Record<string,string>)[key];
                              setForm(f => ({ ...f, [key]: e.target.value }));
                              trackCorrection(key, old, e.target.value);
                            }}
                            style={{ width: "100%", padding: "0.4rem", borderRadius: 4, border: "1px solid #ccc" }}>
                            <option value="">Seleccionar...</option>
                            {opts.map(o => <option key={o} value={o}>{labels ? labels[o] : o}</option>)}
                          </select>
                        </label>
                      ))}
                    </div>

                    {form.impacto && form.urgencia && (
                      <div style={{ background: "#e8f5e9", borderRadius: 4, padding: "0.5rem 0.75rem", marginBottom: 12, fontSize: "0.85rem" }}>
                        <strong>Prioridad calculada:</strong> {PRIORITY_LABELS[computePriority(form.impacto, form.urgencia)]}
                      </div>
                    )}

                    {suggestion && (
                      <div style={{ marginBottom: 12, textAlign: "right" }}>
                        <button type="button" onClick={applySuggestion}
                          style={{ background: "#e8eaf6", color: "#283593", border: "1px solid #9fa8da", borderRadius: 4, padding: "0.3rem 0.75rem", fontSize: "0.8rem", cursor: "pointer" }}>
                          Aplicar sugerencia Gemini
                        </button>
                      </div>
                    )}

                    <label style={{ display: "block", marginBottom: 12 }}>
                      <div style={{ fontSize: "0.8rem", fontWeight: 600, marginBottom: 4 }}>Resumen *</div>
                      <textarea value={form.resumen} onChange={e => setForm(f => ({ ...f, resumen: e.target.value }))}
                        rows={2} placeholder="Resumen del problema..."
                        style={{ width: "100%", padding: "0.4rem", borderRadius: 4, border: "1px solid #ccc", boxSizing: "border-box" }} />
                    </label>

                    <label style={{ display: "block", marginBottom: 12 }}>
                      <div style={{ fontSize: "0.8rem", fontWeight: 600, marginBottom: 4 }}>Respuesta al solicitante *</div>
                      <textarea value={form.respuesta} onChange={e => setForm(f => ({ ...f, respuesta: e.target.value }))}
                        rows={3} placeholder="Respuesta..."
                        style={{ width: "100%", padding: "0.4rem", borderRadius: 4, border: "1px solid #ccc", boxSizing: "border-box" }} />
                    </label>

                    <label style={{ display: "block", marginBottom: 16 }}>
                      <div style={{ fontSize: "0.8rem", fontWeight: 600, marginBottom: 4 }}>
                        Utilidad de la sugerencia IA: <strong>{form.utilidad}/5</strong>
                      </div>
                      <input type="range" min={1} max={5} value={form.utilidad} onChange={e => setForm(f => ({ ...f, utilidad: +e.target.value }))}
                        style={{ width: "100%" }} />
                      <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.7rem", color: "#888" }}>
                        <span>1 Sin utilidad</span><span>3 Parcialmente útil</span><span>5 Muy útil</span>
                      </div>
                    </label>

                    {corrections.length > 0 && (
                      <div style={{ background: "#fff8e1", borderRadius: 4, padding: "0.5rem 0.75rem", marginBottom: 12, fontSize: "0.8rem" }}>
                        <strong>Correcciones registradas:</strong> {corrections.join(", ")}
                      </div>
                    )}

                    {msg && <div style={{ color: "#c62828", marginBottom: 8 }}>{msg}</div>}
                    <div style={{ display: "flex", gap: 12 }}>
                      <button type="submit" disabled={loading}
                        style={{ background: "#6a1b9a", color: "#fff", border: "none", borderRadius: 4, padding: "0.5rem 1.5rem", cursor: "pointer" }}>
                        ✓ Confirmar
                      </button>
                      <button type="button" onClick={handleAbort}
                        style={{ background: "#b71c1c", color: "#fff", border: "none", borderRadius: 4, padding: "0.5rem 1rem", cursor: "pointer" }}>
                        Abandonar
                      </button>
                    </div>
                  </form>
                )}

                {phase === "done" && result && (
                  <div style={{ textAlign: "center" }}>
                    <div style={{ fontSize: "2rem", marginBottom: 8 }}>✅</div>
                    <p><strong>Tiempo:</strong> {fmt(Math.round(result.duration))} ({result.duration.toFixed(1)}s)</p>
                    <p><strong>Prioridad calculada:</strong> {PRIORITY_LABELS[result.prioridad]}</p>
                    {suggestion && <p style={{ fontSize: "0.85rem", color: "#555" }}>Latencia Gemini: {suggestion.latency_ms ? `${suggestion.latency_ms.toFixed(0)}ms` : "—"} · Costo est.: {suggestion.cost_clp ? `${suggestion.cost_clp.toFixed(3)} CLP` : "—"}</p>}
                    {currentIdx < tickets.length - 1
                      ? <button onClick={handleNext} style={{ background: "#6a1b9a", color: "#fff", border: "none", borderRadius: 4, padding: "0.5rem 1.5rem", cursor: "pointer" }}>Siguiente ticket →</button>
                      : <p style={{ color: "#2e7d32", fontWeight: 600 }}>Has completado todos los tickets.</p>
                    }
                  </div>
                )}
              </div>

              {/* Suggestion panel */}
              {suggestion && phase === "running" && (
                <div style={{ background: "#f3e5f5", border: "1px solid #ce93d8", borderRadius: 8, padding: "1rem", fontSize: "0.85rem" }}>
                  <div style={{ fontWeight: 600, color: "#6a1b9a", marginBottom: 8 }}>
                    🤖 Sugerencia Gemini {suggestion.is_mock && <span style={{ color: "#e65100", fontWeight: 400 }}>(mock)</span>}
                  </div>
                  <table style={{ width: "100%", borderCollapse: "collapse" }}>
                    <tbody>
                      {[
                        ["Categoría", suggestion.categoria && CATEGORY_LABELS[suggestion.categoria as TicketCategory]],
                        ["Impacto", suggestion.impacto],
                        ["Urgencia", suggestion.urgencia],
                        ["Confianza", suggestion.confianza],
                      ].map(([k, v]) => v ? (
                        <tr key={k as string}>
                          <td style={{ color: "#7b1fa2", fontWeight: 600, paddingRight: 8, paddingBottom: 4 }}>{k}</td>
                          <td>{v}</td>
                        </tr>
                      ) : null)}
                    </tbody>
                  </table>
                  {suggestion.justificacion && (
                    <div style={{ marginTop: 8, borderTop: "1px solid #ce93d8", paddingTop: 8, color: "#555" }}>
                      <strong>Justificación:</strong><br />{suggestion.justificacion}
                    </div>
                  )}
                  {suggestion.resumen && (
                    <div style={{ marginTop: 8, color: "#555" }}>
                      <strong>Resumen sugerido:</strong><br />{suggestion.resumen}
                    </div>
                  )}
                  <div style={{ marginTop: 8, borderTop: "1px solid #ce93d8", paddingTop: 8, fontSize: "0.75rem", color: "#888" }}>
                    Latencia: {suggestion.latency_ms ? `${suggestion.latency_ms.toFixed(0)}ms` : "—"} ·
                    Tokens: {suggestion.tokens_in ?? "—"}↑ {suggestion.tokens_out ?? "—"}↓ ·
                    Costo: {suggestion.cost_clp ? `${suggestion.cost_clp.toFixed(3)} CLP` : "—"}
                  </div>
                  <p style={{ marginTop: 8, fontSize: "0.75rem", color: "#777", fontStyle: "italic" }}>
                    La sugerencia es orientativa. La decisión final siempre es tuya.
                  </p>
                </div>
              )}
            </div>
          )}
        </>
      )}
    </div>
  );
}
