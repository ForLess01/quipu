import { useEffect, useRef, useState, useSyncExternalStore } from "react";

/** How long "Back Online" stays visible after a reconnect. */
export const BACK_ONLINE_MS = 5000;

function subscribe(onChange: () => void) {
  window.addEventListener("online", onChange);
  window.addEventListener("offline", onChange);
  return () => {
    window.removeEventListener("online", onChange);
    window.removeEventListener("offline", onChange);
  };
}

const getSnapshot = () => navigator.onLine;
const getServerSnapshot = () => true;

export interface OnlineStatus {
  isOnline: boolean;
  /** True for a few seconds after the connection returns. */
  justReconnected: boolean;
}

export function useOnlineStatus(): OnlineStatus {
  const isOnline = useSyncExternalStore(subscribe, getSnapshot, getServerSnapshot);
  const [justReconnected, setJustReconnected] = useState(false);
  const wasOffline = useRef(!isOnline);

  useEffect(() => {
    if (!isOnline) {
      wasOffline.current = true;
      setJustReconnected(false);
      return;
    }
    if (!wasOffline.current) return;
    wasOffline.current = false;
    setJustReconnected(true);
    const timer = window.setTimeout(() => setJustReconnected(false), BACK_ONLINE_MS);
    return () => window.clearTimeout(timer);
  }, [isOnline]);

  return { isOnline, justReconnected };
}
