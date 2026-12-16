import { Wifi, WifiOff } from "lucide-react";

import { useOnlineStatus } from "./useOnlineStatus";

/** Header status: text + icon, announced politely (docs/13:101,106). */
export function ConnectivityStatus() {
  const { isOnline, justReconnected } = useOnlineStatus();
  const label = !isOnline
    ? "Offline · Local Library"
    : justReconnected
      ? "Back Online"
      : "Online";
  const Icon = isOnline ? Wifi : WifiOff;
  const tone = isOnline ? "text-ready" : "text-pending";

  return (
    <div
      role="status"
      aria-live="polite"
      className={`inline-flex min-h-8 items-center gap-2 rounded-badge border border-subtle bg-card px-3 text-sm font-medium ${tone}`}
    >
      <Icon aria-hidden="true" size={16} />
      <span>{label}</span>
    </div>
  );
}
