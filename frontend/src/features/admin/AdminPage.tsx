import { FlaskConical, KeyRound, Undo2 } from "lucide-react";
import { useState, type FormEvent } from "react";

import type { AdminOverviewResponse, CtRunResponse, TransitionResponse } from "../../api";
import { useServices } from "../../app/services";
import { Button } from "../../components/Button";
import { Card } from "../../components/Card";
import { StateNotice } from "../../components/StateNotice";
import { StatusBadge, type Tone } from "../../components/StatusBadge";
import { describeError, isAdminKeyError } from "../shared/errors";
import { ForestPlot } from "./ForestPlot";
import { PageHeader } from "../../components/PageHeader";

type TabId = "telemetry" | "cvc" | "registry" | "pipelines";

const TABS: Array<{ id: TabId; label: string }> = [
  { id: "telemetry", label: "Telemetry & Quarantine" },
  { id: "cvc", label: "Champion vs Challenger" },
  { id: "registry", label: "Model Registry & Rollback" },
  { id: "pipelines", label: "Pipelines & Live Chaos Tests" },
];

const VERDICTS: Record<string, { label: string; tone: Tone }> = {
  REJECT: { label: "REJECTED", tone: "danger" },
  BLOCK: { label: "BLOCKED", tone: "danger" },
  WAIT: { label: "WAIT", tone: "pending" },
  PROPOSE_PILOT: { label: "PILOT PROPOSED", tone: "ready" },
};

const cap = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);
const n = (v: unknown) => (typeof v === "number" ? v : Number(v ?? 0));

function Stat({ label, value }: { label: string; value: number }) {
  return (
    <Card>
      <span className="text-sm text-muted">{label}</span>
      <span className="tabular text-2xl font-semibold">{value}</span>
    </Card>
  );
}

function Verdict({ gate }: { gate: CtRunResponse["gate_decision"] }) {
  const v = VERDICTS[gate.verdict] ?? { label: gate.verdict, tone: "neutral" as Tone };
  return <StatusBadge tone={v.tone}>{v.label}</StatusBadge>;
}

interface ConsoleProps {
  adminKey: string;
  overview: AdminOverviewResponse;
  onOverview: (o: AdminOverviewResponse) => void;
  onKeyRejected: () => void;
}

function Console({ adminKey, overview, onOverview, onKeyRejected }: ConsoleProps) {
  const services = useServices();
  const [tab, setTab] = useState<TabId>("telemetry");
  const [ct, setCt] = useState<CtRunResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [reason, setReason] = useState("");
  const [audit, setAudit] = useState<TransitionResponse | null>(null);

  async function guarded(action: () => Promise<void>) {
    setBusy(true);
    setError(null);
    try {
      await action();
      onOverview(await services.client.adminOverview(adminKey));
    } catch (e) {
      if (isAdminKeyError(e)) onKeyRejected();
      setError(describeError(e));
    } finally {
      setBusy(false);
    }
  }

  const runCt = (mode: "clean_batch" | "poisoned_batch") =>
    guarded(async () => setCt(await services.client.adminCtRun(adminKey, mode)));

  const rollback = () =>
    guarded(async () => {
      const target = overview.rollback_target;
      if (!target) return;
      setAudit(
        await services.client.adminRollback(adminKey, {
          target_release_id: target.release_id,
          expected_active_release: overview.active_release?.release_id ?? null,
          reason: reason.trim(),
        }),
      );
      setReason("");
    });

  const cvcSource =
    (ct?.champion_vs_challenger as Record<string, unknown> | undefined) ??
    (overview.candidate_release?.metrics?.champion_vs_challenger as Record<string, unknown> | undefined);
  const stats = overview.quarantine_stats;

  return (
    <div className="flex min-w-0 flex-col gap-4">
      <p className="font-medium">{`Environment: ${cap(services.env)} · Active: ${overview.active_release?.release_id ?? "none"}`}</p>
      <div role="tablist" aria-label="Console sections" className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-4">
        {TABS.map((t) => (
          <button
            key={t.id}
            type="button"
            role="tab"
            id={`admin-tab-${t.id}`}
            aria-selected={tab === t.id}
            aria-controls={`admin-panel-${t.id}`}
            onClick={() => setTab(t.id)}
            className={`min-h-12 rounded-card border px-3 font-medium ${tab === t.id ? "border-brand bg-brand/10 text-brand" : "border-subtle bg-card"}`}
          >
            {t.label}
          </button>
        ))}
      </div>
      {error && <StateNotice kind="error" title="Action failed">{error}</StateNotice>}

      <div role="tabpanel" id={`admin-panel-${tab}`} aria-labelledby={`admin-tab-${tab}`} className="flex min-w-0 flex-col gap-3">
        {tab === "telemetry" && (
          <>
            <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
              <Stat label="Pending review" value={stats.pending} />
              <Stat label="Accepted" value={stats.accepted} />
              <Stat label="Excluded by rule" value={stats.excluded_rule} />
              <Stat label="Quarantined by anomaly check" value={stats.quarantined_iforest} />
            </div>
            {overview.batches.length === 0 && <StateNotice kind="empty" title="No batches yet." />}
            <ul className="flex flex-col gap-2">
              {overview.batches.map((b) => (
                <li key={b.batch_id}>
                  <Card>
                    <span className="break-all font-medium">{b.batch_id}</span>
                    <span className="tabular text-sm text-muted">
                      Received {b.received_count} · Accepted {b.accepted_count} · Duplicates {b.duplicate_count} · Excluded {b.rule_excluded_count} · Quarantined {b.iforest_quarantined}
                    </span>
                  </Card>
                </li>
              ))}
            </ul>
          </>
        )}

        {tab === "cvc" &&
          (cvcSource ? (
            <Card>
              <h2 className="font-semibold">Bootstrap 95% CI</h2>
              <ForestPlot delta={n(cvcSource.delta_top5_pp)} lo={n(cvcSource.bootstrap_ci95_lo_pp)} hi={n(cvcSource.bootstrap_ci95_hi_pp)} />
              <p className="tabular text-sm">
                {`Top-5 difference ${n(cvcSource.delta_top5_pp)} pp · n = ${n(cvcSource.n)} · McNemar p = ${n(cvcSource.mcnemar_p)}`}
              </p>
              {ct && <Verdict gate={ct.gate_decision} />}
            </Card>
          ) : (
            <StateNotice kind="empty" title="No comparison yet.">
              Run a CT batch in Pipelines &amp; Live Chaos Tests to see the champion against the challenger.
            </StateNotice>
          ))}

        {tab === "registry" && (
          <>
            <div className="overflow-x-auto rounded-card border border-subtle">
              <table className="w-full min-w-0 text-left text-sm">
                <thead>
                  <tr className="border-b border-subtle">
                    <th className="p-3">Release</th>
                    <th className="p-3">Status</th>
                    <th className="p-3">Gate</th>
                  </tr>
                </thead>
                <tbody>
                  {overview.releases.map((r) => (
                    <tr key={r.release_id} className="border-b border-subtle">
                      <td className="break-all p-3 font-medium">{r.release_id}</td>
                      <td className="p-3">{r.status}</td>
                      <td className="p-3">{r.gate_decision}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <Card>
              <label className="flex flex-col gap-1 text-sm font-medium">
                Reason for rollback
                <textarea
                  value={reason}
                  maxLength={500}
                  onChange={(e) => setReason(e.target.value)}
                  rows={2}
                  className="min-h-16 w-full min-w-0 rounded-card border border-subtle bg-canvas p-3 text-base"
                />
              </label>
              <Button variant="danger" disabled={busy || reason.trim() === "" || !overview.rollback_target} onClick={() => void rollback()}>
                <Undo2 aria-hidden="true" size={20} />
                Rollback to Previous Stable
              </Button>
              {!overview.rollback_target && <span className="text-sm text-muted">No previous stable release is available.</span>}
              {audit && (
                <p role="status" className="text-sm font-medium">
                  {`Audit entry #${audit.audit_id} recorded. Active release: ${audit.new_active}`}
                </p>
              )}
            </Card>
          </>
        )}

        {tab === "pipelines" && (
          <>
            <ul className="flex flex-col gap-2">
              {overview.pipelines.map((p) => (
                <li key={p.name}>
                  <Card>
                    <span className="font-medium">{p.name}</span>
                    <span className="tabular text-sm text-muted">{`Runs: ${p.runs} · Last run: ${p.last_run_at ?? "never"}`}</span>
                  </Card>
                </li>
              ))}
            </ul>
            <div className="flex flex-col gap-2 sm:flex-row">
              <Button variant="danger" disabled={busy} onClick={() => void runCt("poisoned_batch")}>
                <FlaskConical aria-hidden="true" size={20} />
                Run CT — 20x Poisoned Batch
              </Button>
              <Button disabled={busy} onClick={() => void runCt("clean_batch")}>
                <FlaskConical aria-hidden="true" size={20} />
                Run CT — Clean Batch
              </Button>
            </div>
            {busy && <StateNotice kind="loading" title="Running the batch…" />}
            {ct && (
              <Card>
                <Verdict gate={ct.gate_decision} />
                <p className="break-words text-sm">{ct.gate_decision.reason}</p>
                <p className="text-sm text-muted">{`Active release: ${overview.active_release?.release_id ?? "none"} · ${ct.gate_decision.promoted ? "Candidate promoted" : "Active release unchanged"}`}</p>
              </Card>
            )}
          </>
        )}
      </div>
    </div>
  );
}

export function AdminPage() {
  const services = useServices();
  const [typed, setTyped] = useState("");
  const [key, setKey] = useState<string | null>(null);
  const [overview, setOverview] = useState<AdminOverviewResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function unlock(event: FormEvent) {
    event.preventDefault();
    setLoading(true);
    setError(null);
    try {
      // The key lives only in this component's memory and is sent only as the X-Admin-Key header.
      const result = await services.client.adminOverview(typed);
      setOverview(result);
      setKey(typed);
      setTyped("");
    } catch (e) {
      setError(describeError(e));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="flex min-w-0 flex-col gap-4">
      <PageHeader title="IT Console" />
      {key === null || overview === null ? (
        <form onSubmit={(e) => void unlock(e)} className="flex max-w-md flex-col gap-3">
          <label className="flex flex-col gap-1 font-medium">
            Admin key
            <input
              type="password"
              autoComplete="off"
              value={typed}
              onChange={(e) => setTyped(e.target.value)}
              className="min-h-12 min-w-0 rounded-card border border-subtle bg-card px-4 text-base"
            />
          </label>
          <Button type="submit" variant="primary" disabled={typed === "" || loading}>
            <KeyRound aria-hidden="true" size={20} />
            Unlock Console
          </Button>
          {loading && <StateNotice kind="loading" title="Checking the key…" />}
          {error && <StateNotice kind="error" title="Could not unlock">{error}</StateNotice>}
        </form>
      ) : (
        <Console
          adminKey={key}
          overview={overview}
          onOverview={setOverview}
          onKeyRejected={() => {
            setKey(null);
            setOverview(null);
            setError("The admin key was rejected. Enter it again.");
          }}
        />
      )}
    </div>
  );
}
