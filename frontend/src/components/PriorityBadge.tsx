import type { PriorityLevel } from "../types";
import { PRIORITY_LABELS } from "../types";

const COLORS: Record<PriorityLevel, { bg: string; color: string }> = {
  critica: { bg: "#b71c1c", color: "#fff" },
  alta: { bg: "#e53935", color: "#fff" },
  media: { bg: "#f57c00", color: "#fff" },
  baja: { bg: "#388e3c", color: "#fff" },
  pendiente_informacion: { bg: "#616161", color: "#fff" },
};

export default function PriorityBadge({ priority }: { priority: PriorityLevel }) {
  const c = COLORS[priority] || { bg: "#9e9e9e", color: "#fff" };
  return (
    <span style={{ background: c.bg, color: c.color, padding: "0.2rem 0.6rem", borderRadius: 12, fontSize: "0.78rem", fontWeight: 600 }}>
      {PRIORITY_LABELS[priority] ?? priority}
    </span>
  );
}
