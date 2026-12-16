import { AlertTriangle, Inbox, WifiOff, type LucideIcon } from "lucide-react";
import type { ReactNode } from "react";

import { QuipuKnots } from "./QuipuLoader";

export type NoticeKind = "empty" | "loading" | "error" | "offline";

const ICONS: Record<Exclude<NoticeKind, "loading">, LucideIcon> = {
  empty: Inbox,
  error: AlertTriangle,
  offline: WifiOff,
};

interface Props {
  kind: NoticeKind;
  title: string;
  children?: ReactNode;
  action?: ReactNode;
}

function NoticeIcon({ kind }: { kind: Exclude<NoticeKind, "loading"> }) {
  const Icon = ICONS[kind];
  return <Icon aria-hidden="true" size={20} className="shrink-0" />;
}

/** One block for the Empty, Loading, Error/Partial and Offline states (docs/13:82). */
export function StateNotice({ kind, title, children, action }: Props) {
  const role = kind === "error" ? "alert" : "status";
  return (
    <div
      role={role}
      aria-busy={kind === "loading" || undefined}
      className="notice-enter flex min-w-0 flex-col gap-2 rounded-card border border-subtle bg-card p-4"
    >
      <div className={`flex items-center gap-3 font-semibold ${kind === "error" ? "text-danger" : ""}`}>
        {kind === "loading" ? <QuipuKnots size="sm" /> : <NoticeIcon kind={kind} />}
        <span className="min-w-0 break-words">{title}</span>
      </div>
      {children && <div className="min-w-0 break-words text-sm text-muted">{children}</div>}
      {action && <div className="flex flex-wrap gap-2">{action}</div>}
    </div>
  );
}
