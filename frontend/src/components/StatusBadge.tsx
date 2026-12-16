import { AlertTriangle, CheckCircle2, Clock, Info, type LucideIcon } from "lucide-react";
import type { ReactNode } from "react";

export type Tone = "ready" | "pending" | "danger" | "neutral";

const ICONS: Record<Tone, LucideIcon> = {
  ready: CheckCircle2,
  pending: Clock,
  danger: AlertTriangle,
  neutral: Info,
};

const COLORS: Record<Tone, string> = {
  ready: "text-ready",
  pending: "text-pending",
  danger: "text-danger",
  neutral: "text-muted",
};

/** Status is always text + icon, never color alone (docs/13). */
export function StatusBadge({ tone, children, icon }: { tone: Tone; children: ReactNode; icon?: LucideIcon }) {
  const Icon = icon ?? ICONS[tone];
  return (
    <span
      className={`inline-flex min-h-8 items-center gap-2 rounded-badge border border-subtle bg-card px-3 text-sm font-medium ${COLORS[tone]}`}
    >
      <Icon aria-hidden="true" size={16} />
      <span>{children}</span>
    </span>
  );
}
