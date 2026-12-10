import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../contexts/AuthContext";
import axios from "axios";

export default function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await login(email, password);
      navigate("/tickets");
    } catch (err) {
      if (axios.isAxiosError(err) && err.response?.status === 401) {
        setError("Correo o contraseña incorrectos.");
      } else {
        setError("Error al conectar con el servidor.");
      }
    } finally {
      setLoading(false);
    }
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", minHeight: "100vh", background: "#f5f5f5" }}>
      <div style={{ background: "#1a237e", color: "#fff", padding: "0.5rem 1.5rem", borderRadius: "4px 4px 0 0", width: 380, fontSize: "0.85rem" }}>
        🔵 Modo manual — línea base sin IA
      </div>
      <div style={{ background: "#fff", padding: "2rem", width: 380, boxShadow: "0 2px 8px rgba(0,0,0,0.12)", borderRadius: "0 0 4px 4px" }}>
        <h2 style={{ marginTop: 0, color: "#1a237e" }}>Iniciar sesión</h2>
        <p style={{ color: "#666", fontSize: "0.85rem", marginTop: -8 }}>Sistema de Tickets TI — INACAP</p>

        {error && (
          <div style={{ background: "#ffebee", color: "#c62828", padding: "0.75rem", borderRadius: 4, marginBottom: "1rem", fontSize: "0.9rem" }}>
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit}>
          <div style={{ marginBottom: "1rem" }}>
            <label style={{ display: "block", marginBottom: 4, fontSize: "0.9rem", fontWeight: 600 }}>Correo electrónico</label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
              style={{ width: "100%", padding: "0.5rem", border: "1px solid #ccc", borderRadius: 4, fontSize: "0.95rem", boxSizing: "border-box" }}
              placeholder="usuario@demo.test"
            />
          </div>
          <div style={{ marginBottom: "1.5rem" }}>
            <label style={{ display: "block", marginBottom: 4, fontSize: "0.9rem", fontWeight: 600 }}>Contraseña</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              style={{ width: "100%", padding: "0.5rem", border: "1px solid #ccc", borderRadius: 4, fontSize: "0.95rem", boxSizing: "border-box" }}
            />
          </div>
          <button
            type="submit"
            disabled={loading}
            style={{ width: "100%", padding: "0.65rem", background: "#1a237e", color: "#fff", border: "none", borderRadius: 4, fontSize: "1rem", cursor: loading ? "wait" : "pointer" }}
          >
            {loading ? "Entrando..." : "Entrar"}
          </button>
        </form>

        <div style={{ marginTop: "1.5rem", padding: "0.75rem", background: "#e8eaf6", borderRadius: 4, fontSize: "0.8rem" }}>
          <strong>Cuentas demo:</strong><br />
          admin@demo.test / Demo1234!<br />
          tecnico@demo.test / Demo1234!<br />
          solicitante@demo.test / Demo1234!
        </div>
      </div>
    </div>
  );
}
