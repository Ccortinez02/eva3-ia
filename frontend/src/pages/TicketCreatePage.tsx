import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { createTicket } from "../api/tickets";
import axios from "axios";

export default function TicketCreatePage() {
  const navigate = useNavigate();
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [error, setError] = useState("");
  const [fieldErrors, setFieldErrors] = useState<{ title?: string; description?: string }>({});
  const [loading, setLoading] = useState(false);

  function validate() {
    const errs: { title?: string; description?: string } = {};
    if (!title.trim()) errs.title = "El título es obligatorio";
    else if (title.trim().length > 150) errs.title = `Máximo 150 caracteres (actual: ${title.trim().length})`;
    if (!description.trim()) errs.description = "La descripción es obligatoria";
    else if (description.trim().length > 2000) errs.description = `Máximo 2000 caracteres (actual: ${description.trim().length})`;
    return errs;
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    const errs = validate();
    if (Object.keys(errs).length > 0) { setFieldErrors(errs); return; }
    setFieldErrors({});
    setError("");
    setLoading(true);
    try {
      const ticket = await createTicket(title.trim(), description.trim());
      navigate(`/tickets/${ticket.id}`);
    } catch (err) {
      if (axios.isAxiosError(err) && err.response?.data?.detail) {
        setError(String(err.response.data.detail));
      } else {
        setError("Error al crear el ticket.");
      }
    } finally {
      setLoading(false);
    }
  }

  return (
    <div style={{ maxWidth: 650 }}>
      <h2>Registrar nuevo ticket</h2>

      {error && (
        <div style={{ background: "#ffebee", color: "#c62828", padding: "0.75rem", borderRadius: 4, marginBottom: "1rem" }}>
          {error}
        </div>
      )}

      <form onSubmit={handleSubmit} style={{ background: "#fff", padding: "1.5rem", borderRadius: 4, boxShadow: "0 1px 3px rgba(0,0,0,0.1)" }}>
        <div style={{ marginBottom: "1.25rem" }}>
          <label style={{ display: "block", marginBottom: 4, fontWeight: 600, fontSize: "0.9rem" }}>
            Título <span style={{ color: "#666", fontWeight: 400 }}>(máx. 150 caracteres)</span>
          </label>
          <input
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            maxLength={151}
            style={{ width: "100%", padding: "0.5rem", border: `1px solid ${fieldErrors.title ? "#c62828" : "#ccc"}`, borderRadius: 4, fontSize: "0.95rem", boxSizing: "border-box" }}
            placeholder="Descripción breve del problema"
          />
          {fieldErrors.title && <div style={{ color: "#c62828", fontSize: "0.82rem", marginTop: 4 }}>{fieldErrors.title}</div>}
          <div style={{ color: "#666", fontSize: "0.78rem", marginTop: 2 }}>{title.trim().length}/150</div>
        </div>

        <div style={{ marginBottom: "1.5rem" }}>
          <label style={{ display: "block", marginBottom: 4, fontWeight: 600, fontSize: "0.9rem" }}>
            Descripción <span style={{ color: "#666", fontWeight: 400 }}>(máx. 2000 caracteres)</span>
          </label>
          <textarea
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            rows={6}
            style={{ width: "100%", padding: "0.5rem", border: `1px solid ${fieldErrors.description ? "#c62828" : "#ccc"}`, borderRadius: 4, fontSize: "0.95rem", boxSizing: "border-box", resize: "vertical" }}
            placeholder="Descripción detallada del problema, pasos para reproducirlo, equipo afectado..."
          />
          {fieldErrors.description && <div style={{ color: "#c62828", fontSize: "0.82rem", marginTop: 4 }}>{fieldErrors.description}</div>}
          <div style={{ color: "#666", fontSize: "0.78rem", marginTop: 2 }}>{description.trim().length}/2000</div>
        </div>

        <div style={{ display: "flex", gap: "1rem" }}>
          <button
            type="submit"
            disabled={loading}
            style={{ padding: "0.6rem 1.5rem", background: "#1a237e", color: "#fff", border: "none", borderRadius: 4, cursor: loading ? "wait" : "pointer", fontSize: "0.95rem" }}
          >
            {loading ? "Enviando..." : "Registrar ticket"}
          </button>
          <button
            type="button"
            onClick={() => navigate("/tickets")}
            style={{ padding: "0.6rem 1.5rem", background: "#fff", color: "#333", border: "1px solid #ccc", borderRadius: 4, cursor: "pointer", fontSize: "0.95rem" }}
          >
            Cancelar
          </button>
        </div>
      </form>
    </div>
  );
}
