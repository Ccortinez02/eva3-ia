import type { TicketStatus } from "../types";
import { STATUS_LABELS } from "../types";

const COLORS: Record<TicketStatus, { bg: string; color: string }> = {
  recibido: { bg: "#1565c0", color: "#fff" },
  en_revision: { bg: "#6a1b9a", color: "#fff" },
  pendiente_informacion: { bg: "#e65100", color: "#fff" },
  clasificado: { bg: "#2e7d32", color: "#fff" },
};

export default function StatusBadge({ status }: { status: TicketStatus }) {
  const c = COLORS[status] || { bg: "#9e9e9e", color: "#fff" };
  return (
    <span style={{ background: c.bg, color: c.color, padding: "0.2rem 0.6rem", borderRadius: 12, fontSize: "0.78rem", fontWeight: 600 }}>
      {STATUS_LABELS[status] ?? status}
    </span>
  );
}
