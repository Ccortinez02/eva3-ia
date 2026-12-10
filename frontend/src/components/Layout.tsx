import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../contexts/AuthContext";

export default function Layout({ children }: { children: React.ReactNode }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  async function handleLogout() {
    await logout();
    navigate("/login");
  }

  const canMetrics = user && ["tecnico", "supervisor", "administrador"].includes(user.role);
  const canEval = canMetrics;
  const canValidate = user && ["supervisor", "administrador"].includes(user.role);

  return (
    <div style={{ fontFamily: "system-ui, sans-serif", minHeight: "100vh", background: "#f5f5f5" }}>
      <nav style={{ background: "#1a237e", color: "#fff", padding: "0.75rem 1.5rem", display: "flex", alignItems: "center", gap: "1.5rem" }}>
        <span style={{ fontWeight: 700, fontSize: "1.1rem" }}>EVA3 — Tickets TI</span>
        <div style={{ display: "flex", gap: "1rem", flex: 1 }}>
          <Link to="/tickets" style={{ color: "#fff", textDecoration: "none" }}>Tickets</Link>
          <Link to="/tickets/new" style={{ color: "#fff", textDecoration: "none" }}>Nuevo ticket</Link>
          {canMetrics && <Link to="/metrics" style={{ color: "#fff", textDecoration: "none" }}>Métricas</Link>}
          {canEval && <Link to="/evaluation/manual" style={{ color: "#fff", textDecoration: "none" }}>Eval. Manual</Link>}
          {canEval && <Link to="/evaluation/assisted" style={{ color: "#fff", textDecoration: "none" }}>Eval. Asistida</Link>}
          {canValidate && <Link to="/validation" style={{ color: "#fff", textDecoration: "none" }}>Validación</Link>}
          {canValidate && <Link to="/experiment/progress" style={{ color: "#fff", textDecoration: "none" }}>Progreso Exp.</Link>}
        </div>
        {user && (
          <div style={{ display: "flex", alignItems: "center", gap: "1rem" }}>
            <span style={{ fontSize: "0.85rem", opacity: 0.85 }}>{user.full_name} · {user.role}</span>
            <button onClick={handleLogout} style={{ background: "none", border: "1px solid rgba(255,255,255,0.5)", color: "#fff", padding: "0.25rem 0.75rem", borderRadius: 4, cursor: "pointer" }}>
              Cerrar sesión
            </button>
          </div>
        )}
      </nav>

      <div style={{ background: "#1565c0", color: "#fff", padding: "0.4rem 1.5rem", fontSize: "0.85rem", display: "flex", alignItems: "center", gap: "0.5rem" }}>
        <span style={{ display: "inline-block", width: 10, height: 10, borderRadius: "50%", background: "#64b5f6" }} />
        Modo manual — línea base sin IA
      </div>

      <main style={{ padding: "1.5rem", maxWidth: 1100, margin: "0 auto" }}>
        {children}
      </main>
    </div>
  );
}
