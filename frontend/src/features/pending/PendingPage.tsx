import { CheckCircle2, Clock, Download, ListChecks, Trash2 } from "lucide-react";
import { useState } from "react";

import { TOPICS, type TopicId } from "../../api";
import { useOnlineStatus } from "../../app/useOnlineStatus";
import { useServices } from "../../app/services";
import { Button, LinkButton } from "../../components/Button";
import { Card } from "../../components/Card";
import { StateNotice } from "../../components/StateNotice";
import { StatusBadge } from "../../components/StatusBadge";
import { listPending, removePending, type PendingRecord } from "../../offline";
import { PERU_CATALOG } from "../shared/constants";
import { describeError } from "../shared/errors";
import { formatBytes } from "../shared/format";
import { downloadQueuedDoc, downloadQueuedTopic, RouteRequiredError } from "../shared/pipeline";
import { useAsyncData } from "../shared/useAsyncData";
import { PageHeader } from "../../components/PageHeader";

const keyOf = (p: PendingRecord) => `${p.kind}:${p.item_id}`;

function labelOf(p: PendingRecord): string {
  if (p.kind === "topic") return TOPICS[p.item_id as TopicId]?.label ?? p.item_id;
  return PERU_CATALOG.find((c) => c.id === p.item_id)?.title ?? p.item_id;
}

export function PendingPage() {
  const services = useServices();
  const { isOnline } = useOnlineStatus();
  const { state, reload } = useAsyncData(async () => listPending(await services.getDb()), [services]);
  const [busy, setBusy] = useState<string[]>([]);
  const [done, setDone] = useState<string[]>([]);
  const [errors, setErrors] = useState<Record<string, string>>({});

  async function run(p: PendingRecord) {
    const k = keyOf(p);
    setBusy((b) => [...b, k]);
    setErrors((e) => {
      const { [k]: _gone, ...rest } = e;
      return rest;
    });
    try {
      const db = await services.getDb();
      if (p.kind === "topic" && p.filters) {
        await downloadQueuedTopic(db, services.client, p.item_id as TopicId, p.filters);
      } else {
        await downloadQueuedDoc(db, services.client, p.item_id, p.estimated_bytes);
      }
      setDone((d) => [...d, k]);
    } catch (e) {
      const message = e instanceof RouteRequiredError
        ? "Open Guided Route and save this reading from its suggestions before downloading."
        : describeError(e);
      setErrors((prev) => ({ ...prev, [k]: message }));
    } finally {
      setBusy((b) => b.filter((x) => x !== k));
      services.notifyPendingChanged();
      reload();
    }
  }

  async function remove(p: PendingRecord) {
    await removePending(await services.getDb(), p.kind, p.item_id);
    services.notifyPendingChanged();
    reload();
  }

  const items = state.status === "ready" ? state.data : [];
  const open = items.filter((p) => p.status !== "downloaded");
  const anyBusy = busy.length > 0;

  return (
    <div className="flex min-w-0 flex-col gap-4">
      <PageHeader title="Pending" lede="Topics and readings that will download when you are back online." />
      {state.status === "loading" && <StateNotice kind="loading" title="Loading your queue…" />}
      {state.status === "error" && <StateNotice kind="error" title="Could not open your queue">{describeError(state.error)}</StateNotice>}
      {state.status === "ready" && items.length === 0 && (
        <StateNotice kind="empty" title="Nothing is waiting.">
          Topics and links you save while offline appear here.
        </StateNotice>
      )}
      {done.length > 0 && <p role="status" className="font-medium">Saved. Open it from Library.</p>}
      {items.length > 0 && (
        <div className="flex flex-col gap-2">
          <Button variant="primary" disabled={!isOnline || open.length === 0 || anyBusy} onClick={() => void (async () => { for (const p of open) await run(p); })()}>
            <ListChecks aria-hidden="true" size={20} />
            Download All Now
          </Button>
          {!isOnline && <span className="text-sm text-muted">Requires Internet</span>}
        </div>
      )}
      <ul className="flex flex-col gap-3">
        {items.map((p) => {
          const k = keyOf(p);
          const downloaded = p.status === "downloaded";
          return (
            <li key={k}>
              <Card>
                <div className="flex min-w-0 flex-wrap items-center justify-between gap-2">
                  <span className="min-w-0 break-words font-medium">{labelOf(p)}</span>
                  <span className="text-xs font-medium text-muted">{p.kind === "topic" ? "Topic" : "Reading"}</span>
                </div>
                {p.estimated_bytes > 0 && <span className="tabular text-sm text-muted">{formatBytes(p.estimated_bytes)}</span>}
                {downloaded ? (
                  <StatusBadge tone="ready" icon={CheckCircle2}>Downloaded</StatusBadge>
                ) : p.status === "results_ready" ? (
                  <StatusBadge tone="pending">Results ready</StatusBadge>
                ) : (
                  <StatusBadge tone="pending" icon={Clock}>
                    {isOnline ? "Waiting to download" : "Waiting for Internet"}
                  </StatusBadge>
                )}
                {errors[k] && <StateNotice kind="error" title="Download failed">{errors[k]}</StateNotice>}
                <div className="flex flex-wrap gap-2">
                  {!downloaded && (
                    <Button
                      aria-label={`Download Now ${labelOf(p)}`}
                      disabled={!isOnline || busy.includes(k)}
                      onClick={() => void run(p)}
                    >
                      <Download aria-hidden="true" size={20} />
                      {busy.includes(k) ? "Downloading…" : "Download Now"}
                    </Button>
                  )}
                  <Button aria-label={`Remove ${labelOf(p)}`} onClick={() => void remove(p)}>
                    <Trash2 aria-hidden="true" size={18} />
                    Remove
                  </Button>
                </div>
              </Card>
            </li>
          );
        })}
      </ul>
      {done.length > 0 && <LinkButton to="/library">Go to Library</LinkButton>}
    </div>
  );
}
