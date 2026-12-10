import { useState, useEffect, useRef } from "react";
import { startEvaluation, finishEvaluation, abortEvaluation } from "../api/tickets";
import type { TicketCategory, ImpactLevel, UrgencyLevel, PriorityLevel } from "../types";
import { CATEGORY_LABELS, PRIORITY_LABELS } from "../types";

// Synthetic reference tickets — loaded from datasets/evaluacion_50.json via backend
// Here we just reference by ticket_ref_id; actual content comes from /api/validation/tickets/{id}
import client from "../api/client";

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

export default function EvaluationManualPage() {
  const [tickets, setTickets] = useState<RefTicket[]>([]);
  const [currentIdx, setCurrentIdx] = useState(0);
  const [evaluator, setEvaluator] = useState("");
  const [phase, setPhase] = useState<"select"|"ready"|"running"|"done">("select");
  const [sessionId, setSessionId] = useState("");
  const [elapsed, setElapsed] = useState(0);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const [form, setForm] = useState({ categoria: "" as TicketCategory, impacto: "" as ImpactLevel, urgencia: "" as UrgencyLevel, resumen: "", respuesta: "" });
  const [result, setResult] = useState<{ duration: number; prioridad: PriorityLevel } | null>(null);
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
      const s = await startEvaluation(ticket.id, evaluator, "A");
      setSessionId(s.session_id);
      setPhase("running");
      startTimer();
      setForm({ categoria: "" as TicketCategory, impacto: "" as ImpactLevel, urgencia: "" as UrgencyLevel, resumen: "", respuesta: "" });
      setMsg("");
    } catch { setMsg("Error al iniciar sesión"); }
    finally { setLoading(false); }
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
      });
      stopTimer();
      setResult({ duration: s.duration_seconds ?? 0, prioridad: (s.prioridad_calculada as PriorityLevel) ?? "pendiente_informacion" });
      setPhase("done");
    } catch { setMsg("Error al guardar"); }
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
    setMsg("");
  }

  const fmt = (s: number) => `${Math.floor(s/60).toString().padStart(2,"0")}:${(s%60).toString().padStart(2,"0")}`;

  return (
    <div>
      <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 16 }}>
        <h2 style={{ margin: 0 }}>Evaluación Manual — Escenario A</h2>
        <span style={{ background: "#1565c0", color: "#fff", borderRadius: 12, padding: "0.2rem 0.75rem", fontSize: "0.8rem" }}>
          🔵 Sin IA — Solo clasificación humana
        </span>
      </div>

      {tickets.length === 0 && <p style={{ color: "#888" }}>Cargando tickets... (requiere rol supervisor o administrador)</p>}

      {tickets.length > 0 && (
        <>
          <div style={{ color: "#555", marginBottom: 12, fontSize: "0.9rem" }}>
            Ticket <strong>{currentIdx + 1}</strong> de <strong>{tickets.length}</strong>
          </div>

          {/* Evaluator selector */}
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
                style={{ background: "#1565c0", color: "#fff", border: "none", borderRadius: 4, padding: "0.5rem 1.5rem", cursor: "pointer" }}>
                Continuar
              </button>
            </div>
          )}

          {phase !== "select" && ticket && (
            <div style={{ background: "#fff", border: "1px solid #ddd", borderRadius: 8, padding: "1.5rem" }}>
              <div style={{ fontFamily: "monospace", fontSize: "0.8rem", color: "#888", marginBottom: 4 }}>{ticket.id}</div>
              <h3 style={{ margin: "0 0 8px" }}>{ticket.titulo}</h3>
              <p style={{ color: "#444", whiteSpace: "pre-wrap", fontSize: "0.9rem", marginBottom: 16, borderLeft: "3px solid #1565c0", paddingLeft: 12 }}>
                {ticket.descripcion}
              </p>

              {phase === "ready" && (
                <div style={{ textAlign: "center" }}>
                  <p style={{ color: "#555", marginBottom: 16 }}>Lee el ticket y cuando estés listo, haz clic en "Comenzar" para iniciar el cronómetro.</p>
                  <button onClick={handleBegin} disabled={loading}
                    style={{ background: "#2e7d32", color: "#fff", border: "none", borderRadius: 4, padding: "0.75rem 2rem", fontSize: "1.1rem", cursor: "pointer" }}>
                    ▶ Comenzar
                  </button>
                </div>
              )}

              {phase === "running" && (
                <form onSubmit={handleConfirm}>
                  <div style={{ display: "flex", alignItems: "center", gap: 16, marginBottom: 16 }}>
                    <div style={{ background: "#1a237e", color: "#fff", borderRadius: 8, padding: "0.5rem 1rem", fontFamily: "monospace", fontSize: "1.5rem" }}>
                      ⏱ {fmt(elapsed)}
                    </div>
                    <span style={{ color: "#555", fontSize: "0.85rem" }}>Evaluador: <strong>{evaluator}</strong></span>
                  </div>

                  <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 12, marginBottom: 12 }}>
                    <label>
                      <div style={{ fontSize: "0.8rem", fontWeight: 600, marginBottom: 4 }}>Categoría *</div>
                      <select value={form.categoria} onChange={e => setForm(f => ({ ...f, categoria: e.target.value as TicketCategory }))}
                        style={{ width: "100%", padding: "0.4rem", borderRadius: 4, border: "1px solid #ccc" }}>
                        <option value="">Seleccionar...</option>
                        {CATEGORIES.map(c => <option key={c} value={c}>{CATEGORY_LABELS[c]}</option>)}
                      </select>
                    </label>
                    <label>
                      <div style={{ fontSize: "0.8rem", fontWeight: 600, marginBottom: 4 }}>Impacto *</div>
                      <select value={form.impacto} onChange={e => setForm(f => ({ ...f, impacto: e.target.value as ImpactLevel }))}
                        style={{ width: "100%", padding: "0.4rem", borderRadius: 4, border: "1px solid #ccc" }}>
                        <option value="">Seleccionar...</option>
                        {IMPACTS.map(i => <option key={i} value={i}>{i}</option>)}
                      </select>
                    </label>
                    <label>
                      <div style={{ fontSize: "0.8rem", fontWeight: 600, marginBottom: 4 }}>Urgencia *</div>
                      <select value={form.urgencia} onChange={e => setForm(f => ({ ...f, urgencia: e.target.value as UrgencyLevel }))}
                        style={{ width: "100%", padding: "0.4rem", borderRadius: 4, border: "1px solid #ccc" }}>
                        <option value="">Seleccionar...</option>
                        {URGENCIES.map(u => <option key={u} value={u}>{u}</option>)}
                      </select>
                    </label>
                  </div>

                  {form.impacto && form.urgencia && (
                    <div style={{ background: "#e8f5e9", borderRadius: 4, padding: "0.5rem 0.75rem", marginBottom: 12, fontSize: "0.85rem" }}>
                      <strong>Prioridad calculada:</strong> {PRIORITY_LABELS[computePriority(form.impacto, form.urgencia)]}
                    </div>
                  )}

                  <label style={{ display: "block", marginBottom: 12 }}>
                    <div style={{ fontSize: "0.8rem", fontWeight: 600, marginBottom: 4 }}>Resumen *</div>
                    <textarea value={form.resumen} onChange={e => setForm(f => ({ ...f, resumen: e.target.value }))}
                      rows={2} placeholder="Resumen del problema..." style={{ width: "100%", padding: "0.4rem", borderRadius: 4, border: "1px solid #ccc", boxSizing: "border-box" }} />
                  </label>

                  <label style={{ display: "block", marginBottom: 16 }}>
                    <div style={{ fontSize: "0.8rem", fontWeight: 600, marginBottom: 4 }}>Respuesta inicial *</div>
                    <textarea value={form.respuesta} onChange={e => setForm(f => ({ ...f, respuesta: e.target.value }))}
                      rows={3} placeholder="Respuesta al solicitante..." style={{ width: "100%", padding: "0.4rem", borderRadius: 4, border: "1px solid #ccc", boxSizing: "border-box" }} />
                  </label>

                  {msg && <div style={{ color: "#c62828", marginBottom: 8 }}>{msg}</div>}
                  <div style={{ display: "flex", gap: 12 }}>
                    <button type="submit" disabled={loading} style={{ background: "#1565c0", color: "#fff", border: "none", borderRadius: 4, padding: "0.5rem 1.5rem", cursor: "pointer" }}>
                      ✓ Confirmar
                    </button>
                    <button type="button" onClick={handleAbort} style={{ background: "#b71c1c", color: "#fff", border: "none", borderRadius: 4, padding: "0.5rem 1rem", cursor: "pointer" }}>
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
                  {currentIdx < tickets.length - 1
                    ? <button onClick={handleNext} style={{ background: "#1565c0", color: "#fff", border: "none", borderRadius: 4, padding: "0.5rem 1.5rem", cursor: "pointer" }}>Siguiente ticket →</button>
                    : <p style={{ color: "#2e7d32", fontWeight: 600 }}>Has completado todos los tickets.</p>
                  }
                </div>
              )}
            </div>
          )}
        </>
      )}
    </div>
  );
}
