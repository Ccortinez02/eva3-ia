import { useState, useEffect } from "react";
import {
  listValidationTickets, submitValidation, getValidationProgress, freezeDataset,
  getAuditRecommendations,
} from "../api/tickets";
import type { ValidationTicket, ValidationProgress, TicketCategory, ImpactLevel, UrgencyLevel } from "../types";
import { CATEGORY_LABELS, PRIORITY_LABELS } from "../types";

const CATEGORIES: TicketCategory[] = [
  "accesos_autenticacion","conectividad_redes","hardware","software_aplicaciones",
  "sistemas_corporativos","correo_electronico","seguridad_informatica","impresion_perifericos","otros",
];
const IMPACTS: ImpactLevel[] = ["alto","medio","bajo","desconocido"];
const URGENCIES: UrgencyLevel[] = ["alta","media","baja","desconocido"];

type AuditTicket = {
  id: string;
  titulo: string;
  estado: "CONSISTENTE"|"CORRECCION_PROPUESTA"|"AMBIGUO"|"INFORMACION_INSUFICIENTE"|"REQUIERE_REVISION_HUMANA";
  es_ambiguo: boolean;
  informacion_insuficiente: boolean;
  requiere_revision_humana: boolean;
  etiquetas_originales: Record<string, string>;
  propuesta: Record<string, string>;
  discrepancias: Record<string, {original:string;propuesta:string}>;
  justificacion_categoria: string;
  categoria_alternativa?: string;
};

type AuditData = {
  available: boolean;
  advertencia?: string;
  total?: number;
  consistentes?: number;
  correcciones_propuestas?: number;
  ambiguos?: number;
  info_insuficiente?: number;
  requieren_revision_humana?: number;
  tickets?: AuditTicket[];
};

type FilterTab = "todos" | "consistentes" | "discrepancias" | "ambiguos" | "info_insuficiente" | "revision_humana";

function computePriority(impact: string, urgency: string): string {
  if (impact === "desconocido" || urgency === "desconocido") return "pendiente_informacion";
  const M: Record<string, string> = {
    "alto-baja":"media","alto-media":"alta","alto-alta":"critica",
    "medio-baja":"baja","medio-media":"media","medio-alta":"alta",
    "bajo-baja":"baja","bajo-media":"baja","bajo-alta":"media",
  };
  return M[`${impact}-${urgency}`] ?? "pendiente_informacion";
}

const ESTADO_BADGE: Record<AuditTicket["estado"], { label: string; color: string; bg: string }> = {
  CONSISTENTE:              { label: "Consistente",          color: "#1b5e20", bg: "#e8f5e9" },
  CORRECCION_PROPUESTA:     { label: "Corrección propuesta", color: "#e65100", bg: "#fff3e0" },
  AMBIGUO:                  { label: "Ambiguo",              color: "#6a1a00", bg: "#fff8e1" },
  INFORMACION_INSUFICIENTE: { label: "Info insuficiente",    color: "#555",    bg: "#f5f5f5" },
  REQUIERE_REVISION_HUMANA: { label: "Revisión humana",      color: "#b71c1c", bg: "#ffebee" },
};

function StatusBadge({ status }: { status: string }) {
  const colors: Record<string, { color: string; bg: string }> = {
    aprobado:        { color: "#1b5e20", bg: "#e8f5e9" },
    consensuado:     { color: "#1b5e20", bg: "#e8f5e9" },
    corregido:       { color: "#e65100", bg: "#fff3e0" },
    desacuerdo:      { color: "#b71c1c", bg: "#ffebee" },
    revisado_por_uno:{ color: "#1565c0", bg: "#e3f2fd" },
    pendiente:       { color: "#555",    bg: "#f5f5f5" },
  };
  const c = colors[status] ?? { color: "#555", bg: "#f5f5f5" };
  return (
    <span style={{ fontSize: "0.68rem", fontWeight: 700, padding: "1px 6px", borderRadius: 3,
      color: c.color, background: c.bg, border: `1px solid ${c.color}44` }}>
      {status}
    </span>
  );
}

export default function ValidationPage() {
  const [tickets, setTickets] = useState<ValidationTicket[]>([]);
  const [progress, setProgress] = useState<ValidationProgress | null>(null);
  const [audit, setAudit] = useState<AuditData | null>(null);
  const [selected, setSelected] = useState<ValidationTicket | null>(null);
  const [form, setForm] = useState({ categoria: "", impacto: "", urgencia: "", approved_by: "", observations: "", status: "aprobado" });
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState("");
  const [filterTab, setFilterTab] = useState<FilterTab>("todos");
  const [showBatchModal, setShowBatchModal] = useState(false);
  const [batchName, setBatchName] = useState("");
  const [batchSaving, setBatchSaving] = useState(false);
  const [batchMsg, setBatchMsg] = useState("");

  async function load() {
    const [t, p] = await Promise.all([listValidationTickets(), getValidationProgress()]);
    setTickets(t);
    setProgress(p);
  }

  async function loadAudit() {
    try {
      const a = await getAuditRecommendations();
      setAudit(a);
    } catch {
      setAudit({ available: false });
    }
  }

  useEffect(() => { load(); loadAudit(); }, []);

  function selectTicket(t: ValidationTicket) {
    setSelected(t);
    setForm({
      categoria: t.approved_categoria ?? t.original_categoria,
      impacto: t.approved_impacto ?? t.original_impacto,
      urgencia: t.approved_urgencia ?? t.original_urgencia,
      approved_by: t.approved_by ?? "",
      observations: t.observations ?? "",
      status: t.validation_status === "pendiente" ? "aprobado" : t.validation_status,
    });
    setMsg("");
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!selected) return;
    if (!form.approved_by.trim()) { setMsg("Ingresa tu nombre como validador."); return; }
    setSaving(true);
    try {
      await submitValidation(selected.id, {
        approved_categoria: form.categoria,
        approved_impacto: form.impacto,
        approved_urgencia: form.urgencia,
        approved_prioridad: computePriority(form.impacto, form.urgencia),
        approved_by: form.approved_by,
        observations: form.observations || undefined,
        status: form.status,
      });
      setMsg("✓ Guardado");
      await load();
    } catch {
      setMsg("Error al guardar");
    } finally { setSaving(false); }
  }

  async function handleFreeze() {
    if (!progress?.ready_to_freeze) return;
    const name = prompt("Nombre del integrante que congela el dataset:");
    if (!name) return;
    await freezeDataset(name);
    await load();
  }

  async function handleBatchApprove() {
    if (!batchName.trim()) { setBatchMsg("Ingresa tu nombre."); return; }
    if (!audit?.tickets) return;
    setBatchSaving(true);
    setBatchMsg("");
    const consistentes = audit.tickets.filter(t => t.estado === "CONSISTENTE");
    let ok = 0, fail = 0;
    for (const at of consistentes) {
      const original = tickets.find(t => t.id === at.id);
      if (!original) continue;
      try {
        await submitValidation(at.id, {
          approved_categoria: original.original_categoria,
          approved_impacto: original.original_impacto,
          approved_urgencia: original.original_urgencia,
          approved_prioridad: original.original_prioridad,
          approved_by: batchName,
          observations: "Aprobado por lote — ambos revisores IA confirmaron etiquetas originales.",
          status: "aprobado",
        });
        ok++;
      } catch { fail++; }
    }
    await load();
    setBatchMsg(`✓ ${ok} aprobados${fail ? ` · ${fail} fallos` : ""}`);
    setBatchSaving(false);
    if (!fail) setShowBatchModal(false);
  }

  // Build audit map keyed by ticket id
  const auditMap: Record<string, AuditTicket> = {};
  if (audit?.tickets) {
    for (const a of audit.tickets) auditMap[a.id] = a;
  }

  // Filter tickets by tab
  const filteredTickets = tickets.filter(t => {
    const a = auditMap[t.id];
    if (filterTab === "todos") return true;
    if (filterTab === "consistentes") return a?.estado === "CONSISTENTE";
    if (filterTab === "discrepancias") return a?.estado === "CORRECCION_PROPUESTA";
    if (filterTab === "ambiguos") return a?.estado === "AMBIGUO";
    if (filterTab === "info_insuficiente") return a?.estado === "INFORMACION_INSUFICIENTE";
    if (filterTab === "revision_humana") return a?.estado === "REQUIERE_REVISION_HUMANA";
    return true;
  });

  const selectedAudit = selected ? auditMap[selected.id] : undefined;
  const auditBadge = selectedAudit ? ESTADO_BADGE[selectedAudit.estado] : null;

  const TAB_LABELS: Record<FilterTab, string> = {
    todos:          `Todos (${tickets.length})`,
    consistentes:   `Consistentes (${audit?.consistentes ?? "…"})`,
    discrepancias:  `Correcciones (${audit?.correcciones_propuestas ?? "…"})`,
    ambiguos:       `Ambiguos (${audit?.ambiguos ?? "…"})`,
    info_insuficiente: `Info insuf. (${audit?.info_insuficiente ?? "…"})`,
    revision_humana:   `Rev. humana (${audit?.requieren_revision_humana ?? "…"})`,
  };

  return (
    <div>
      <h2 style={{ marginBottom: 4 }}>Validación de dataset — Etiquetas de referencia</h2>
      <p style={{ color: "#555", fontSize: "0.9rem", marginBottom: 12 }}>
        Revisa y aprueba las etiquetas de referencia de los 50 tickets de evaluación.
        <strong> No se muestran predicciones de Gemini.</strong>
      </p>

      {/* Audit warning banner */}
      {audit?.available && audit.advertencia && (
        <div style={{ background: "#fff8e1", border: "1px solid #f9a825", borderRadius: 6, padding: "0.6rem 0.9rem",
          marginBottom: 12, fontSize: "0.82rem", color: "#6a1a00" }}>
          <strong>Aviso:</strong> {audit.advertencia}
        </div>
      )}

      {/* Progress bar */}
      {progress && (
        <div style={{ background: "#fff", border: "1px solid #ddd", borderRadius: 8, padding: "1rem", marginBottom: 12 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8 }}>
            <span>
              <strong>{progress.aprobados}/{progress.total}</strong> aprobados ·{" "}
              {progress.pendientes} pendientes ·{" "}
              {progress.desacuerdos} desacuerdos
            </span>
            <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
              {audit?.available && audit.consistentes! > 0 && !progress.frozen && (
                <button onClick={() => setShowBatchModal(true)}
                  style={{ background: "#2e7d32", color: "#fff", border: "none", borderRadius: 4,
                    padding: "0.4rem 0.9rem", cursor: "pointer", fontSize: "0.85rem" }}>
                  Aprobar {audit.consistentes} consistentes por lote
                </button>
              )}
              {progress.frozen
                ? <span style={{ color: "#1565c0", fontWeight: 600 }}>Congelado el {progress.frozen_at?.substring(0,10)} por {progress.frozen_by}</span>
                : <button onClick={handleFreeze} disabled={!progress.ready_to_freeze}
                    style={{ background: progress.ready_to_freeze ? "#1565c0" : "#ccc", color: "#fff",
                      border: "none", borderRadius: 4, padding: "0.4rem 1rem",
                      cursor: progress.ready_to_freeze ? "pointer" : "not-allowed" }}>
                    Congelar dataset
                  </button>
              }
            </div>
          </div>
          <div style={{ marginTop: 8, background: "#e3f2fd", borderRadius: 4, height: 8 }}>
            <div style={{ background: "#1565c0", height: 8, borderRadius: 4,
              width: `${progress.total > 0 ? (progress.aprobados/progress.total)*100 : 0}%`, transition: "width 0.3s" }} />
          </div>
        </div>
      )}

      {/* Audit stats strip */}
      {audit?.available && (
        <div style={{ display: "flex", gap: 8, marginBottom: 12, flexWrap: "wrap" }}>
          {[
            { label: "Consistentes", val: audit.consistentes, color: "#1b5e20", bg: "#e8f5e9" },
            { label: "Correcciones", val: audit.correcciones_propuestas, color: "#e65100", bg: "#fff3e0" },
            { label: "Ambiguos",     val: audit.ambiguos,              color: "#6a1a00", bg: "#fff8e1" },
            { label: "Info insuf.",  val: audit.info_insuficiente,      color: "#555",    bg: "#f5f5f5" },
            { label: "Rev. humana",  val: audit.requieren_revision_humana, color: "#b71c1c", bg: "#ffebee" },
          ].map(s => (
            <div key={s.label} style={{ background: s.bg, border: `1px solid ${s.color}44`, borderRadius: 6,
              padding: "0.35rem 0.75rem", fontSize: "0.82rem", color: s.color, fontWeight: 600 }}>
              {s.label}: {s.val ?? "…"}
            </div>
          ))}
        </div>
      )}

      {/* Filter tabs */}
      <div style={{ display: "flex", gap: 4, marginBottom: 10, flexWrap: "wrap" }}>
        {(Object.keys(TAB_LABELS) as FilterTab[]).map(tab => (
          <button key={tab} onClick={() => setFilterTab(tab)}
            style={{ padding: "0.3rem 0.75rem", fontSize: "0.8rem", borderRadius: 4, cursor: "pointer",
              border: "1px solid #ccc",
              background: filterTab === tab ? "#1565c0" : "#fff",
              color: filterTab === tab ? "#fff" : "#333",
              fontWeight: filterTab === tab ? 700 : 400 }}>
            {TAB_LABELS[tab]}
          </button>
        ))}
      </div>

      <div style={{ display: "flex", gap: 16 }}>
        {/* Ticket list */}
        <div style={{ width: 260, flexShrink: 0 }}>
          <div style={{ background: "#fff", border: "1px solid #ddd", borderRadius: 8, overflow: "hidden", maxHeight: "70vh", overflowY: "auto" }}>
            {filteredTickets.length === 0 && (
              <div style={{ padding: "1rem", color: "#888", fontSize: "0.85rem" }}>Sin tickets en este filtro.</div>
            )}
            {filteredTickets.map((t, i) => {
              const a = auditMap[t.id];
              const ab = a ? ESTADO_BADGE[a.estado] : null;
              return (
                <div key={t.id} onClick={() => selectTicket(t)}
                  style={{ padding: "0.6rem 0.75rem", cursor: "pointer", borderBottom: "1px solid #f0f0f0",
                    background: selected?.id === t.id ? "#e3f2fd" : i % 2 === 0 ? "#fafafa" : "#fff" }}>
                  <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 2 }}>
                    <span style={{ fontSize: "0.73rem", fontFamily: "monospace", color: "#888" }}>{t.id}</span>
                    <StatusBadge status={t.validation_status} />
                  </div>
                  <div style={{ fontSize: "0.82rem", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{t.titulo}</div>
                  {ab && (
                    <span style={{ fontSize: "0.68rem", color: ab.color, background: ab.bg, padding: "1px 5px",
                      borderRadius: 3, marginTop: 2, display: "inline-block", border: `1px solid ${ab.color}44` }}>
                      {ab.label}
                    </span>
                  )}
                </div>
              );
            })}
          </div>
        </div>

        {/* Detail panel */}
        {selected ? (
          <div style={{ flex: 1, background: "#fff", border: "1px solid #ddd", borderRadius: 8, padding: "1rem", overflowY: "auto", maxHeight: "70vh" }}>
            <div style={{ fontFamily: "monospace", fontSize: "0.8rem", color: "#888", marginBottom: 4 }}>{selected.id} · tipo: {selected.tipo}</div>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 8 }}>
              <h3 style={{ margin: 0, flex: 1 }}>{selected.titulo}</h3>
              {auditBadge && (
                <span style={{ fontSize: "0.75rem", fontWeight: 700, padding: "2px 8px", borderRadius: 4,
                  color: auditBadge.color, background: auditBadge.bg, border: `1px solid ${auditBadge.color}55`,
                  marginLeft: 8, whiteSpace: "nowrap" }}>
                  {auditBadge.label}
                </span>
              )}
            </div>
            <p style={{ color: "#444", fontSize: "0.9rem", whiteSpace: "pre-wrap", marginBottom: 12 }}>{selected.descripcion}</p>

            <div style={{ background: "#f5f5f5", borderRadius: 4, padding: "0.75rem", marginBottom: 12, fontSize: "0.85rem" }}>
              <strong>Etiquetas originales propuestas:</strong><br />
              Categoría: {selected.original_categoria} · Impacto: {selected.original_impacto} · Urgencia: {selected.original_urgencia} · Prioridad: {selected.original_prioridad}
            </div>

            {/* Audit recommendation panel */}
            {selectedAudit && selectedAudit.estado !== "CONSISTENTE" && (
              <div style={{ background: auditBadge!.bg, border: `1px solid ${auditBadge!.color}55`,
                borderRadius: 6, padding: "0.75rem", marginBottom: 12, fontSize: "0.85rem" }}>
                <strong style={{ color: auditBadge!.color }}>Recomendación IA (revisar antes de aprobar)</strong>
                {selectedAudit.categoria_alternativa && (
                  <div style={{ marginTop: 6 }}>
                    <strong>Categoría alternativa válida:</strong> {selectedAudit.categoria_alternativa}
                  </div>
                )}
                {Object.keys(selectedAudit.discrepancias).length > 0 && (
                  <div style={{ marginTop: 6 }}>
                    <strong>Discrepancias:</strong>
                    {Object.entries(selectedAudit.discrepancias).map(([k, d]) => (
                      <div key={k} style={{ marginLeft: 12 }}>
                        {k}: original=<strong>{(d as {original:string;propuesta:string}).original}</strong> → propuesta=<strong>{(d as {original:string;propuesta:string}).propuesta}</strong>
                      </div>
                    ))}
                  </div>
                )}
                {selectedAudit.justificacion_categoria && (
                  <div style={{ marginTop: 6, color: "#444" }}>
                    <strong>Justificación:</strong> {selectedAudit.justificacion_categoria}
                  </div>
                )}
              </div>
            )}

            <form onSubmit={handleSubmit}>
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 12, marginBottom: 12 }}>
                <label>
                  <div style={{ fontSize: "0.8rem", fontWeight: 600, marginBottom: 4 }}>Categoría</div>
                  <select value={form.categoria} onChange={e => setForm(f => ({ ...f, categoria: e.target.value }))}
                    style={{ width: "100%", padding: "0.4rem", borderRadius: 4, border: "1px solid #ccc" }}>
                    {CATEGORIES.map(c => <option key={c} value={c}>{CATEGORY_LABELS[c]}</option>)}
                  </select>
                </label>
                <label>
                  <div style={{ fontSize: "0.8rem", fontWeight: 600, marginBottom: 4 }}>Impacto</div>
                  <select value={form.impacto} onChange={e => setForm(f => ({ ...f, impacto: e.target.value }))}
                    style={{ width: "100%", padding: "0.4rem", borderRadius: 4, border: "1px solid #ccc" }}>
                    {IMPACTS.map(i => <option key={i} value={i}>{i}</option>)}
                  </select>
                </label>
                <label>
                  <div style={{ fontSize: "0.8rem", fontWeight: 600, marginBottom: 4 }}>Urgencia</div>
                  <select value={form.urgencia} onChange={e => setForm(f => ({ ...f, urgencia: e.target.value }))}
                    style={{ width: "100%", padding: "0.4rem", borderRadius: 4, border: "1px solid #ccc" }}>
                    {URGENCIES.map(u => <option key={u} value={u}>{u}</option>)}
                  </select>
                </label>
              </div>

              <div style={{ background: "#e8f5e9", borderRadius: 4, padding: "0.5rem 0.75rem", marginBottom: 12, fontSize: "0.85rem" }}>
                <strong>Prioridad calculada (backend):</strong> {PRIORITY_LABELS[computePriority(form.impacto, form.urgencia) as keyof typeof PRIORITY_LABELS] ?? computePriority(form.impacto, form.urgencia)}
              </div>

              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12, marginBottom: 12 }}>
                <label>
                  <div style={{ fontSize: "0.8rem", fontWeight: 600, marginBottom: 4 }}>Validado por *</div>
                  <input value={form.approved_by} onChange={e => setForm(f => ({ ...f, approved_by: e.target.value }))}
                    placeholder="Tu nombre" style={{ width: "100%", padding: "0.4rem", borderRadius: 4, border: "1px solid #ccc", boxSizing: "border-box" }} />
                </label>
                <label>
                  <div style={{ fontSize: "0.8rem", fontWeight: 600, marginBottom: 4 }}>Estado</div>
                  <select value={form.status} onChange={e => setForm(f => ({ ...f, status: e.target.value }))}
                    style={{ width: "100%", padding: "0.4rem", borderRadius: 4, border: "1px solid #ccc" }}>
                    <option value="aprobado">Aprobado</option>
                    <option value="corregido">Corregido (se cambió algún campo)</option>
                    <option value="desacuerdo">Desacuerdo (requiere consenso)</option>
                  </select>
                </label>
              </div>

              <label style={{ display: "block", marginBottom: 12 }}>
                <div style={{ fontSize: "0.8rem", fontWeight: 600, marginBottom: 4 }}>Observaciones</div>
                <textarea value={form.observations} onChange={e => setForm(f => ({ ...f, observations: e.target.value }))}
                  rows={2} style={{ width: "100%", padding: "0.4rem", borderRadius: 4, border: "1px solid #ccc", boxSizing: "border-box" }} />
              </label>

              {msg && <div style={{ color: msg.startsWith("✓") ? "#2e7d32" : "#c62828", marginBottom: 8, fontWeight: 600 }}>{msg}</div>}

              <button type="submit" disabled={saving}
                style={{ background: "#1565c0", color: "#fff", border: "none", borderRadius: 4,
                  padding: "0.5rem 1.5rem", cursor: saving ? "not-allowed" : "pointer" }}>
                {saving ? "Guardando..." : "Guardar validación"}
              </button>
            </form>
          </div>
        ) : (
          <div style={{ flex: 1, display: "flex", alignItems: "center", justifyContent: "center", color: "#888" }}>
            Selecciona un ticket de la lista para validar sus etiquetas
          </div>
        )}
      </div>

      {/* Batch approval modal */}
      {showBatchModal && (
        <div style={{ position: "fixed", inset: 0, background: "rgba(0,0,0,0.4)", display: "flex", alignItems: "center", justifyContent: "center", zIndex: 1000 }}>
          <div style={{ background: "#fff", borderRadius: 8, padding: "1.5rem", maxWidth: 480, width: "90%", boxShadow: "0 4px 24px rgba(0,0,0,0.2)" }}>
            <h3 style={{ marginTop: 0, marginBottom: 8 }}>Aprobar lote de consistentes</h3>
            <p style={{ fontSize: "0.9rem", color: "#444", marginBottom: 12 }}>
              Vas a aprobar <strong>{audit?.consistentes}</strong> tickets que ambos revisores IA confirmaron como consistentes con las etiquetas originales.
              <br /><br />
              <strong>Ambos integrantes deben haber leído el lote antes de usar esta acción.</strong> Ver{" "}
              <code>docs/REVISION_HUMANA_SIMPLIFICADA.md</code> para la lista.
            </p>
            <label style={{ display: "block", marginBottom: 12 }}>
              <div style={{ fontSize: "0.85rem", fontWeight: 600, marginBottom: 4 }}>Tu nombre *</div>
              <input value={batchName} onChange={e => setBatchName(e.target.value)}
                placeholder="Ej: Cristopher Cortinez"
                style={{ width: "100%", padding: "0.4rem", borderRadius: 4, border: "1px solid #ccc", boxSizing: "border-box" }} />
            </label>
            {batchMsg && (
              <div style={{ color: batchMsg.startsWith("✓") ? "#2e7d32" : "#c62828", marginBottom: 8, fontWeight: 600 }}>
                {batchMsg}
              </div>
            )}
            <div style={{ display: "flex", gap: 8, justifyContent: "flex-end" }}>
              <button onClick={() => { setShowBatchModal(false); setBatchMsg(""); setBatchName(""); }}
                style={{ background: "#f5f5f5", border: "1px solid #ccc", borderRadius: 4, padding: "0.4rem 1rem", cursor: "pointer" }}>
                Cancelar
              </button>
              <button onClick={handleBatchApprove} disabled={batchSaving}
                style={{ background: "#2e7d32", color: "#fff", border: "none", borderRadius: 4,
                  padding: "0.4rem 1.2rem", cursor: batchSaving ? "not-allowed" : "pointer" }}>
                {batchSaving ? "Aprobando..." : "Confirmar aprobación por lote"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
