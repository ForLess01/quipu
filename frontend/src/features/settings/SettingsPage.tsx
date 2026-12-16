import { RefreshCw, ShieldCheck, ShieldOff } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";

import { useServices, type SyncReport } from "../../app/services";
import { useOnlineStatus } from "../../app/useOnlineStatus";
import { Button } from "../../components/Button";
import { Card } from "../../components/Card";
import { StateNotice } from "../../components/StateNotice";
import { StatusBadge } from "../../components/StatusBadge";
import { describeError } from "../shared/errors";
import { formatBytes } from "../shared/format";
import { useAsyncData } from "../shared/useAsyncData";
import { PageHeader } from "../../components/PageHeader";

interface Snapshot {
  packBytes: number;
  packCount: number;
  quota: { usage: number; quota: number } | null;
  activeRelease: string | null;
  consent: boolean;
  outbox: number;
}

export function SettingsPage() {
  const services = useServices();
  const { isOnline } = useOnlineStatus();
  const { state, reload } = useAsyncData<Snapshot>(async () => {
    const db = await services.getDb();
    const packs = (await db.getAll("packs")).filter((p) => p.status === "ready");
    const active = (await db.get("app_state", "active_local_release"))?.value;
    const telemetry = await services.getTelemetry();
    const estimate =
      typeof navigator !== "undefined" && navigator.storage?.estimate ? await navigator.storage.estimate() : null;
    return {
      packBytes: packs.reduce((n, p) => n + p.total_bytes, 0),
      packCount: packs.length,
      quota: estimate && typeof estimate.quota === "number" ? { usage: estimate.usage ?? 0, quota: estimate.quota } : null,
      activeRelease: typeof active === "string" ? active : null,
      consent: (await telemetry.getConsent()).enabled,
      outbox: await telemetry.outboxSize(),
    };
  }, [services]);
  const [report, setReport] = useState<SyncReport | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [syncing, setSyncing] = useState(false);

  async function toggle(enabled: boolean) {
    setReport(null);
    setError(null);
    const telemetry = await services.getTelemetry();
    await telemetry.setConsent(enabled);
    setMessage(enabled ? null : "Telemetry is off. Unsent events were deleted. Your Pending items are kept.");
    reload();
  }

  async function sync() {
    setSyncing(true);
    setError(null);
    try {
      setReport(await services.syncTelemetry());
    } catch (e) {
      setError(describeError(e));
    } finally {
      setSyncing(false);
      reload();
    }
  }

  return (
    <div className="flex min-w-0 flex-col gap-4">
      <PageHeader title="Settings" />
      {state.status === "loading" && <StateNotice kind="loading" title="Loading settings…" />}
      {state.status === "error" && <StateNotice kind="error" title="Could not load settings">{describeError(state.error)}</StateNotice>}
      {state.status === "ready" && (
        <>
          <Card>
            <h2 className="text-lg font-semibold">Storage</h2>
            <span className="tabular">
              Saved packs: {state.data.packCount} · {formatBytes(state.data.packBytes)}
            </span>
            {state.data.quota && (
              <span className="tabular text-sm text-muted">
                Device storage: {formatBytes(state.data.quota.usage)} of {formatBytes(state.data.quota.quota)} used
              </span>
            )}
          </Card>

          <Card>
            <h2 className="text-lg font-semibold">Privacy</h2>
            <p className="text-sm text-muted">
              Sharing is optional and anonymous. Your searches and notes never leave this device.
            </p>
            <button
              type="button"
              role="switch"
              aria-checked={state.data.consent}
              aria-label="Share anonymized telemetry to improve Quipu"
              onClick={() => void toggle(!state.data.consent)}
              className="flex min-h-12 w-full min-w-0 items-center justify-between gap-3 rounded-card border border-subtle bg-canvas px-4 text-left font-medium"
            >
              <span className="min-w-0 break-words">Share anonymized telemetry to improve Quipu</span>
              <StatusBadge tone={state.data.consent ? "ready" : "neutral"} icon={state.data.consent ? ShieldCheck : ShieldOff}>
                Telemetry: {state.data.consent ? "ON" : "OFF"}
              </StatusBadge>
            </button>
            {message && !state.data.consent && <p role="status" className="text-sm">{message}</p>}
            {state.data.consent && (
              <div className="flex flex-col gap-2">
                <span className="tabular text-sm text-muted">Events waiting: {state.data.outbox}</span>
                <Button onClick={() => void sync()} disabled={!isOnline || syncing}>
                  <RefreshCw aria-hidden="true" size={20} />
                  Sync Telemetry Now
                </Button>
                {!isOnline && <span className="text-sm text-muted">Requires Internet</span>}
                {report && (
                  <p role="status" className="tabular text-sm font-medium">
                    Accepted: {report.accepted} · Already received: {report.alreadyReceived}
                    {report.rejected + report.quarantined > 0 && ` · Not accepted: ${report.rejected + report.quarantined}`}
                  </p>
                )}
                {error && <StateNotice kind="error" title="Sync failed">{error}</StateNotice>}
              </div>
            )}
          </Card>

          <Card>
            <h2 className="text-lg font-semibold">Versions</h2>
            <span>App version: {services.appVersion}</span>
            <span>Active local release: {state.data.activeRelease ?? "None yet"}</span>
          </Card>

          <Link
            to="/admin"
            className="inline-flex min-h-12 items-center justify-center rounded-card border border-subtle bg-card px-4 font-medium"
          >
            IT Console
          </Link>
        </>
      )}
    </div>
  );
}
