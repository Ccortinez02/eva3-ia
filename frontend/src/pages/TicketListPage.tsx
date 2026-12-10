import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { listTickets } from "../api/tickets";
import type { Ticket, TicketStatus } from "../types";
import { STATUS_LABELS } from "../types";
import StatusBadge from "../components/StatusBadge";

export default function TicketListPage() {
  const [tickets, setTickets] = useState<Ticket[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [filterStatus, setFilterStatus] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function load() {
    setLoading(true);
    setError("");
    try {
      const res = await listTickets({ status: filterStatus || undefined, page, page_size: 20 });
      setTickets(res.items);
      setTotal(res.total);
    } catch {
      setError("Error al cargar tickets.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { load(); }, [page, filterStatus]);

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "1rem" }}>
        <h2 style={{ margin: 0 }}>Bandeja de tickets</h2>
        <Link to="/tickets/new" style={{ background: "#1a237e", color: "#fff", padding: "0.5rem 1.25rem", borderRadius: 4, textDecoration: "none", fontSize: "0.95rem" }}>
          + Nuevo ticket
        </Link>
      </div>

      <div style={{ marginBottom: "1rem", display: "flex", gap: "1rem", alignItems: "center" }}>
        <select
          value={filterStatus}
          onChange={(e) => { setFilterStatus(e.target.value); setPage(1); }}
          style={{ padding: "0.4rem", borderRadius: 4, border: "1px solid #ccc" }}
        >
          <option value="">Todos los estados</option>
          {(Object.entries(STATUS_LABELS) as [TicketStatus, string][]).map(([k, v]) => (
            <option key={k} value={k}>{v}</option>
          ))}
        </select>
        <span style={{ fontSize: "0.9rem", color: "#666" }}>{total} ticket(s)</span>
      </div>

      {error && <div style={{ color: "#c62828", padding: "0.75rem", background: "#ffebee", borderRadius: 4, marginBottom: "1rem" }}>{error}</div>}

      {loading ? (
        <p>Cargando...</p>
      ) : tickets.length === 0 ? (
        <div style={{ padding: "2rem", background: "#fff", borderRadius: 4, textAlign: "center", color: "#666" }}>
          Sin tickets {filterStatus ? "con este filtro" : "registrados"}.
        </div>
      ) : (
        <div style={{ background: "#fff", borderRadius: 4, boxShadow: "0 1px 3px rgba(0,0,0,0.1)" }}>
          <table style={{ width: "100%", borderCollapse: "collapse" }}>
            <thead>
              <tr style={{ borderBottom: "2px solid #e0e0e0", background: "#f5f5f5" }}>
                <th style={{ padding: "0.75rem", textAlign: "left", fontSize: "0.85rem" }}>Título</th>
                <th style={{ padding: "0.75rem", textAlign: "left", fontSize: "0.85rem" }}>Estado</th>
                <th style={{ padding: "0.75rem", textAlign: "left", fontSize: "0.85rem" }}>Fecha</th>
                <th style={{ padding: "0.75rem", textAlign: "left", fontSize: "0.85rem" }}>Acciones</th>
              </tr>
            </thead>
            <tbody>
              {tickets.map((t) => (
                <tr key={t.id} style={{ borderBottom: "1px solid #f0f0f0" }}>
                  <td style={{ padding: "0.75rem", maxWidth: 350 }}>
                    <div style={{ fontWeight: 600, fontSize: "0.95rem" }}>{t.title}</div>
                    <div style={{ fontSize: "0.8rem", color: "#666", marginTop: 2 }}>{t.description.slice(0, 80)}...</div>
                  </td>
                  <td style={{ padding: "0.75rem" }}><StatusBadge status={t.status} /></td>
                  <td style={{ padding: "0.75rem", fontSize: "0.85rem", color: "#666" }}>
                    {new Date(t.created_at).toLocaleDateString("es-CL")}
                  </td>
                  <td style={{ padding: "0.75rem" }}>
                    <Link to={`/tickets/${t.id}`} style={{ color: "#1a237e", fontSize: "0.9rem" }}>Ver</Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {total > 20 && (
        <div style={{ display: "flex", gap: "0.5rem", marginTop: "1rem", justifyContent: "center" }}>
          <button onClick={() => setPage((p) => Math.max(1, p - 1))} disabled={page === 1} style={{ padding: "0.4rem 1rem", cursor: "pointer" }}>Anterior</button>
          <span style={{ padding: "0.4rem 1rem", fontSize: "0.9rem" }}>Página {page}</span>
          <button onClick={() => setPage((p) => p + 1)} disabled={page * 20 >= total} style={{ padding: "0.4rem 1rem", cursor: "pointer" }}>Siguiente</button>
        </div>
      )}
    </div>
  );
}
