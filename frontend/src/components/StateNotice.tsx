import { AlertTriangle, Inbox, Loader2, WifiOff, type LucideIcon } from "lucide-react";
import type { ReactNode } from "react";

export type NoticeKind = "empty" | "loading" | "error" | "offline";

const ICONS: Record<NoticeKind, LucideIcon> = {
  empty: Inbox,
  loading: Loader2,
  error: AlertTriangle,
  offline: WifiOff,
};

interface Props {
  kind: NoticeKind;
  title: string;
  children?: ReactNode;
  action?: ReactNode;
}

/** One block for the Empty, Loading, Error/Partial and Offline states (docs/13:82). */
export function StateNotice({ kind, title, children, action }: Props) {
  const Icon = ICONS[kind];
  const role = kind === "error" ? "alert" : "status";
  return (
    <div
      role={role}
      aria-busy={kind === "loading" || undefined}
      className="flex min-w-0 flex-col gap-2 rounded-card border border-subtle bg-card p-4"
    >
      <div className={`flex items-center gap-2 font-semibold ${kind === "error" ? "text-danger" : ""}`}>
        <Icon aria-hidden="true" size={20} className={kind === "loading" ? "animate-spin" : ""} />
        <span className="min-w-0 break-words">{title}</span>
      </div>
      {children && <div className="min-w-0 break-words text-sm text-muted">{children}</div>}
      {action && <div className="flex flex-wrap gap-2">{action}</div>}
    </div>
  );
}
