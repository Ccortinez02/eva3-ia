import { useEffect, useState } from "react";
import { useParams, Link, useNavigate } from "react-router-dom";
import { getTicket, getHistory } from "../api/tickets";
import type { Ticket, HistoryEntry } from "../types";
import StatusBadge from "../components/StatusBadge";
import { useAuth } from "../contexts/AuthContext";

export default function TicketDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { user } = useAuth();
  const navigate = useNavigate();
  const [ticket, setTicket] = useState<Ticket | null>(null);
  const [history, setHistory] = useState<HistoryEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const canClassify = user && ["tecnico", "supervisor", "administrador"].includes(user.role);

  useEffect(() => {
    if (!id) return;
    async function load() {
      try {
        const t = await getTicket(id!);
        setTicket(t);
        if (canClassify) {
          try {
            const h = await getHistory(id!);
            setHistory(h);
          } catch {
            // history not available
          }
        }
      } catch {
        setError("No se pudo cargar el ticket.");
      } finally {
        setLoading(false);
      }
    }
    load();
  }, [id, canClassify]);

  if (loading) return <p>Cargando...</p>;
  if (error) return <div style={{ color: "#c62828", padding: "1rem", background: "#ffebee", borderRadius: 4 }}>{error}</div>;
  if (!ticket) return null;

  return (
    <div style={{ maxWidth: 780 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: "1rem" }}>
        <div>
          <button onClick={() => navigate(-1)} style={{ background: "none", border: "none", color: "#1a237e", cursor: "pointer", fontSize: "0.9rem", padding: 0, marginBottom: 8 }}>
            ← Volver
          </button>
          <h2 style={{ margin: 0 }}>{ticket.title}</h2>
        </div>
        <div style={{ display: "flex", gap: "0.5rem", alignItems: "center", paddingTop: 24 }}>
          <StatusBadge status={ticket.status} />
          {canClassify && (
            <Link
              to={`/tickets/${ticket.id}/classify`}
              style={{ background: "#1a237e", color: "#fff", padding: "0.4rem 1rem", borderRadius: 4, textDecoration: "none", fontSize: "0.9rem" }}
            >
              {ticket.status === "clasificado" ? "Corregir clasificación" : "Clasificar"}
            </Link>
          )}
        </div>
      </div>

      <div style={{ background: "#fff", padding: "1.5rem", borderRadius: 4, boxShadow: "0 1px 3px rgba(0,0,0,0.1)", marginBottom: "1rem" }}>
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "0.75rem", marginBottom: "1rem", fontSize: "0.9rem", color: "#555" }}>
          <div><strong>ID:</strong> <code style={{ fontSize: "0.8rem" }}>{ticket.id}</code></div>
          <div><strong>Modo:</strong> {ticket.mode}</div>
          <div><strong>Creado:</strong> {new Date(ticket.created_at).toLocaleString("es-CL")}</div>
          <div><strong>Actualizado:</strong> {new Date(ticket.updated_at).toLocaleString("es-CL")}</div>
          {ticket.author && <div><strong>Solicitante:</strong> {ticket.author.full_name}</div>}
        </div>
        <div>
          <strong style={{ fontSize: "0.9rem" }}>Descripción:</strong>
          <p style={{ marginTop: 8, whiteSpace: "pre-wrap", color: "#333", lineHeight: 1.6 }}>{ticket.description}</p>
        </div>
      </div>

      {canClassify && history.length > 0 && (
        <div style={{ background: "#fff", padding: "1.5rem", borderRadius: 4, boxShadow: "0 1px 3px rgba(0,0,0,0.1)" }}>
          <h3 style={{ marginTop: 0, fontSize: "1rem" }}>Historial de cambios</h3>
          <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.85rem" }}>
            <thead>
              <tr style={{ borderBottom: "1px solid #e0e0e0", background: "#f5f5f5" }}>
                <th style={{ padding: "0.5rem", textAlign: "left" }}>Acción</th>
                <th style={{ padding: "0.5rem", textAlign: "left" }}>Campo</th>
                <th style={{ padding: "0.5rem", textAlign: "left" }}>Valor anterior</th>
                <th style={{ padding: "0.5rem", textAlign: "left" }}>Valor nuevo</th>
                <th style={{ padding: "0.5rem", textAlign: "left" }}>Motivo</th>
                <th style={{ padding: "0.5rem", textAlign: "left" }}>Fecha</th>
              </tr>
            </thead>
            <tbody>
              {history.map((h) => (
                <tr key={h.id} style={{ borderBottom: "1px solid #f5f5f5" }}>
                  <td style={{ padding: "0.5rem" }}>{h.action}</td>
                  <td style={{ padding: "0.5rem", color: "#555" }}>{h.field_changed ?? "-"}</td>
                  <td style={{ padding: "0.5rem", color: "#b71c1c" }}>{h.old_value ?? "-"}</td>
                  <td style={{ padding: "0.5rem", color: "#2e7d32" }}>{h.new_value ?? "-"}</td>
                  <td style={{ padding: "0.5rem", color: "#555", fontStyle: "italic" }}>{h.reason ?? "-"}</td>
                  <td style={{ padding: "0.5rem", color: "#666" }}>{new Date(h.timestamp).toLocaleString("es-CL")}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
