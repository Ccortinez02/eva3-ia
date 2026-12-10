import { useEffect, useState } from "react";
import { getMetrics, getComparison, listResults } from "../api/tickets";
import type { ComparisonReport, ResultFileMeta } from "../api/tickets";
import type { Metrics } from "../types";
import { STATUS_LABELS, CATEGORY_LABELS } from "../types";
import PriorityBadge from "../components/PriorityBadge";

function StatCard({ label, value, sub }: { label: string; value: string | number; sub?: string }) {
  return (
    <div style={{ background: "#fff", padding: "1rem 1.25rem", borderRadius: 4, boxShadow: "0 1px 3px rgba(0,0,0,0.1)", minWidth: 150 }}>
      <div style={{ fontSize: "0.8rem", color: "#666", marginBottom: 4 }}>{label}</div>
      <div style={{ fontSize: "1.5rem", fontWeight: 700, color: "#1a237e" }}>{value}</div>
      {sub && <div style={{ fontSize: "0.75rem", color: "#888", marginTop: 2 }}>{sub}</div>}
    </div>
  );
}

function DeltaBadge({ delta }: { delta: number | null }) {
  if (delta === null) return <span style={{ color: "#999" }}>—</span>;
  const color = delta > 0 ? "#2e7d32" : delta < 0 ? "#c62828" : "#555";
  const prefix = delta > 0 ? "+" : "";
  return <span style={{ color, fontWeight: 600 }}>{prefix}{delta.toFixed(4)}</span>;
}

function MetaCheck({ value, target, lowerIsBetter = false }: { value: number | null; target: number; lowerIsBetter?: boolean }) {
  if (value === null) return <span style={{ color: "#999" }}>—</span>;
  const meets = lowerIsBetter ? value <= target : value >= target;
  return (
    <span style={{ color: meets ? "#2e7d32" : "#c62828", fontSize: "0.8rem", marginLeft: 4 }}>
      {meets ? "✓" : "✗"} meta: {lowerIsBetter ? "≤" : "≥"}{lowerIsBetter ? target : (target * 100).toFixed(0) + "%"}
    </span>
  );
}

export default function MetricsPage() {
  const [metrics, setMetrics] = useState<Metrics | null>(null);
  const [comparison, setComparison] = useState<ComparisonReport | null>(null);
  const [resultFiles, setResultFiles] = useState<ResultFileMeta[]>([]);
  const [error, setError] = useState("");
  const [compError, setCompError] = useState("");
  const [loading, setLoading] = useState(true);
  const [compLoading, setCompLoading] = useState(false);
  const [showComparison, setShowComparison] = useState(false);

  useEffect(() => {
    getMetrics()
      .then(setMetrics)
      .catch(() => setError("Error al cargar métricas operativas."))
      .finally(() => setLoading(false));

    listResults()
      .then((r) => setResultFiles(r.results))
      .catch(() => {/* no hay resultados aún, es normal */});
  }, []);

  const handleLoadComparison = () => {
    setCompLoading(true);
    setCompError("");
    getComparison()
      .then((r) => { setComparison(r); setShowComparison(true); })
      .catch(() => setCompError("No hay resultados A/B disponibles. Ejecutar run_evaluation.py --scenario A y --scenario B primero."))
      .finally(() => setCompLoading(false));
  };

  if (loading) return <p>Cargando métricas...</p>;
  if (error) return <div style={{ color: "#c62828", padding: "1rem", background: "#ffebee", borderRadius: 4 }}>{error}</div>;
  if (!metrics) return null;

  const hasTimings = metrics.timing_stats.count > 0;

  return (
    <div>
      <h2 style={{ marginBottom: 4 }}>Panel de métricas</h2>
      <p style={{ color: "#666", fontSize: "0.9rem", marginTop: 0, marginBottom: "1.5rem" }}>
        Métricas operativas del sistema + comparación A/B de evaluación formal.
      </p>

      {/* Operational metrics */}
      <h3 style={{ fontSize: "1rem", marginBottom: "0.75rem" }}>Métricas operativas</h3>
      <div style={{ display: "flex", gap: "1rem", marginBottom: "1rem", flexWrap: "wrap" }}>
        <StatCard label="Total tickets" value={metrics.total_tickets} />
        {hasTimings ? (
          <>
            <StatCard label="Mediciones válidas" value={metrics.timing_stats.count} />
            <StatCard label="Tiempo medio (s)" value={metrics.timing_stats.mean?.toFixed(1) ?? "-"} />
            <StatCard label="Tiempo mín (s)" value={metrics.timing_stats.min?.toFixed(1) ?? "-"} />
            <StatCard label="Tiempo máx (s)" value={metrics.timing_stats.max?.toFixed(1) ?? "-"} />
          </>
        ) : (
          <div style={{ background: "#fff", padding: "1rem 1.25rem", borderRadius: 4, boxShadow: "0 1px 3px rgba(0,0,0,0.1)", color: "#666", fontSize: "0.9rem", display: "flex", alignItems: "center" }}>
            Sin mediciones de tiempo registradas aún
          </div>
        )}
      </div>

      <div style={{ background: "#e8eaf6", padding: "0.75rem 1rem", borderRadius: 4, marginBottom: "1.5rem", fontSize: "0.85rem", color: "#1a237e" }}>
        <strong>Tamaño muestral:</strong> {metrics.timing_stats.sample_size_note}
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: "1rem", marginBottom: "2rem" }}>
        <div style={{ background: "#fff", padding: "1.25rem", borderRadius: 4, boxShadow: "0 1px 3px rgba(0,0,0,0.1)" }}>
          <h3 style={{ marginTop: 0, fontSize: "0.95rem" }}>Por estado</h3>
          {Object.keys(metrics.by_status).length === 0 ? (
            <p style={{ color: "#999", fontSize: "0.85rem" }}>Sin datos</p>
          ) : (
            Object.entries(metrics.by_status).map(([k, v]) => (
              <div key={k} style={{ display: "flex", justifyContent: "space-between", padding: "0.4rem 0", borderBottom: "1px solid #f0f0f0", fontSize: "0.9rem" }}>
                <span>{STATUS_LABELS[k as keyof typeof STATUS_LABELS] ?? k}</span>
                <strong>{v}</strong>
              </div>
            ))
          )}
        </div>

        <div style={{ background: "#fff", padding: "1.25rem", borderRadius: 4, boxShadow: "0 1px 3px rgba(0,0,0,0.1)" }}>
          <h3 style={{ marginTop: 0, fontSize: "0.95rem" }}>Por categoría</h3>
          {Object.keys(metrics.by_category).length === 0 ? (
            <p style={{ color: "#999", fontSize: "0.85rem" }}>Sin datos</p>
          ) : (
            Object.entries(metrics.by_category).map(([k, v]) => (
              <div key={k} style={{ display: "flex", justifyContent: "space-between", padding: "0.4rem 0", borderBottom: "1px solid #f0f0f0", fontSize: "0.85rem" }}>
                <span>{CATEGORY_LABELS[k as keyof typeof CATEGORY_LABELS] ?? k}</span>
                <strong>{v}</strong>
              </div>
            ))
          )}
        </div>

        <div style={{ background: "#fff", padding: "1.25rem", borderRadius: 4, boxShadow: "0 1px 3px rgba(0,0,0,0.1)" }}>
          <h3 style={{ marginTop: 0, fontSize: "0.95rem" }}>Por prioridad</h3>
          {Object.keys(metrics.by_priority).length === 0 ? (
            <p style={{ color: "#999", fontSize: "0.85rem" }}>Sin datos</p>
          ) : (
            Object.entries(metrics.by_priority).map(([k, v]) => (
              <div key={k} style={{ display: "flex", justifyContent: "space-between", padding: "0.4rem 0", borderBottom: "1px solid #f0f0f0", fontSize: "0.9rem", alignItems: "center" }}>
                <PriorityBadge priority={k as Parameters<typeof PriorityBadge>[0]["priority"]} />
                <strong>{v}</strong>
              </div>
            ))
          )}
        </div>
      </div>

      {/* A/B Comparison section */}
      <div style={{ borderTop: "2px solid #e8eaf6", paddingTop: "1.5rem" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "1rem" }}>
          <div>
            <h3 style={{ margin: 0, fontSize: "1rem" }}>Comparación A/B — Evaluación formal</h3>
            <p style={{ margin: "4px 0 0", fontSize: "0.82rem", color: "#666" }}>
              Archivos de resultados disponibles: {resultFiles.length}
              {resultFiles.length === 0 && " — Ejecutar run_evaluation.py para generar resultados"}
            </p>
          </div>
          <button
            onClick={handleLoadComparison}
            disabled={compLoading || resultFiles.length === 0}
            style={{
              padding: "0.5rem 1rem",
              background: resultFiles.length === 0 ? "#ccc" : "#1a237e",
              color: "#fff",
              border: "none",
              borderRadius: 4,
              cursor: resultFiles.length === 0 ? "not-allowed" : "pointer",
              fontSize: "0.9rem",
            }}
          >
            {compLoading ? "Cargando..." : "Ver comparación A/B"}
          </button>
        </div>

        {compError && (
          <div style={{ background: "#fff8e1", border: "1px solid #f9a825", padding: "0.75rem 1rem", borderRadius: 4, fontSize: "0.9rem", color: "#5d4037" }}>
            {compError}
          </div>
        )}

        {showComparison && comparison && (
          <div>
            {!comparison.scenario_b.etiquetas_validadas && (
              <div style={{ background: "#fff8e1", border: "1px solid #f9a825", padding: "0.75rem 1rem", borderRadius: 4, fontSize: "0.85rem", color: "#5d4037", marginBottom: "1rem" }}>
                ⚠️ <strong>Etiquetas no validadas por integrantes.</strong> {comparison.caveat}
              </div>
            )}
            {comparison.scenario_b.mock_mode && (
              <div style={{ background: "#fce4ec", border: "1px solid #e91e63", padding: "0.5rem 1rem", borderRadius: 4, fontSize: "0.85rem", color: "#880e4f", marginBottom: "1rem" }}>
                🧪 Escenario B ejecutado en <strong>modo mock</strong> — sin API key real. Las métricas de precisión son orientativas.
              </div>
            )}

            {/* Comparison table */}
            <table style={{ width: "100%", borderCollapse: "collapse", background: "#fff", boxShadow: "0 1px 3px rgba(0,0,0,0.1)", borderRadius: 4, marginBottom: "1rem", fontSize: "0.9rem" }}>
              <thead>
                <tr style={{ background: "#1a237e", color: "#fff" }}>
                  <th style={{ padding: "0.6rem 1rem", textAlign: "left" }}>Métrica</th>
                  <th style={{ padding: "0.6rem 1rem", textAlign: "right" }}>A — Manual</th>
                  <th style={{ padding: "0.6rem 1rem", textAlign: "right" }}>B — LLM</th>
                  <th style={{ padding: "0.6rem 1rem", textAlign: "right" }}>Delta (B−A)</th>
                </tr>
              </thead>
              <tbody>
                {comparison.comparison_rows.map((row, i) => (
                  <tr key={row.metric} style={{ background: i % 2 === 0 ? "#f9f9f9" : "#fff" }}>
                    <td style={{ padding: "0.5rem 1rem" }}>{row.metric}</td>
                    <td style={{ padding: "0.5rem 1rem", textAlign: "right" }}>{row.scenario_a?.toFixed(4) ?? "—"}</td>
                    <td style={{ padding: "0.5rem 1rem", textAlign: "right" }}>{row.scenario_b?.toFixed(4) ?? "—"}</td>
                    <td style={{ padding: "0.5rem 1rem", textAlign: "right" }}><DeltaBadge delta={row.delta} /></td>
                  </tr>
                ))}
              </tbody>
            </table>

            {/* Target compliance */}
            <div style={{ background: "#fff", padding: "1.25rem", borderRadius: 4, boxShadow: "0 1px 3px rgba(0,0,0,0.1)", marginBottom: "1rem" }}>
              <h4 style={{ margin: "0 0 0.75rem", fontSize: "0.9rem" }}>Cumplimiento de metas (Escenario B)</h4>
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: "0.75rem" }}>
                <div>
                  <span style={{ fontSize: "0.85rem", color: "#555" }}>Accuracy categoría</span>
                  <div style={{ fontSize: "1.1rem", fontWeight: 600 }}>
                    {comparison.scenario_b.categoria_accuracy !== null
                      ? (comparison.scenario_b.categoria_accuracy * 100).toFixed(1) + "%"
                      : "—"}
                    <MetaCheck value={comparison.scenario_b.categoria_accuracy} target={0.90} />
                  </div>
                </div>
                <div>
                  <span style={{ fontSize: "0.85rem", color: "#555" }}>Accuracy prioridad</span>
                  <div style={{ fontSize: "1.1rem", fontWeight: 600 }}>
                    {comparison.scenario_b.prioridad_accuracy !== null
                      ? (comparison.scenario_b.prioridad_accuracy * 100).toFixed(1) + "%"
                      : "—"}
                    <MetaCheck value={comparison.scenario_b.prioridad_accuracy} target={0.85} />
                  </div>
                </div>
                <div>
                  <span style={{ fontSize: "0.85rem", color: "#555" }}>Latencia media</span>
                  <div style={{ fontSize: "1.1rem", fontWeight: 600 }}>
                    {comparison.scenario_b.latency_mean_ms !== null
                      ? (comparison.scenario_b.latency_mean_ms / 1000).toFixed(1) + "s"
                      : "—"}
                    <MetaCheck value={comparison.scenario_b.latency_mean_ms} target={10000} lowerIsBetter />
                  </div>
                </div>
              </div>
            </div>

            <div style={{ fontSize: "0.8rem", color: "#777" }}>
              Archivo A: {comparison.file_a} · Archivo B: {comparison.file_b}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
