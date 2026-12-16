import { Route } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";

import { TOPIC_IDS, TOPICS, type RouteSuggestResponse, type TopicId } from "../../api";
import { useOnlineStatus } from "../../app/useOnlineStatus";
import { useServices } from "../../app/services";
import { Button, buttonClass } from "../../components/Button";
import { Card } from "../../components/Card";
import { StateNotice } from "../../components/StateNotice";
import { StatusBadge } from "../../components/StatusBadge";
import { enqueue } from "../../offline";
import { PERU_CATALOG, defaultFilters } from "../shared/constants";
import { DownloadPanel } from "../shared/DownloadPanel";
import { describeError } from "../shared/errors";
import { formatBytes } from "../shared/format";
import { LocalSearch } from "../shared/LocalSearch";
import { queueReading } from "../shared/pipeline";
import { usePackDownload } from "../shared/usePackDownload";
import { AddCoursePdf } from "./AddCoursePdf";
import { PageHeader } from "../../components/PageHeader";

function TopicList() {
  const services = useServices();
  const { isOnline } = useOnlineStatus();
  const [saved, setSaved] = useState<TopicId[]>([]);

  async function saveToPending(id: TopicId) {
    const db = await services.getDb();
    await enqueue(db, { kind: "topic", item_id: id, estimated_bytes: 0, filters: defaultFilters() });
    services.notifyPendingChanged();
    setSaved((s) => (s.includes(id) ? s : [...s, id]));
  }

  return (
    <div className="flex flex-col gap-2" aria-live="polite">
      {TOPIC_IDS.map((id) => {
        const shape =
          "flex min-h-12 w-full min-w-0 flex-col justify-center rounded-card border border-subtle bg-card px-4 py-2 text-left font-medium";
        if (isOnline) {
          return (
            <Link key={id} to={`/planner/${id}`} className={shape}>
              {TOPICS[id].label}
            </Link>
          );
        }
        return (
          <button key={id} type="button" onClick={() => void saveToPending(id)} className={shape}>
            <span className="break-words">{TOPICS[id].label}</span>
            <span className="text-sm font-normal text-muted">
              {saved.includes(id) ? "Saved to Pending" : "Requires Internet · Tap to save to Pending"}
            </span>
          </button>
        );
      })}
    </div>
  );
}

function GuidedRoute() {
  const services = useServices();
  const { isOnline } = useOnlineStatus();
  const [start, setStart] = useState("");
  const [goal, setGoal] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [route, setRoute] = useState<RouteSuggestResponse | null>(null);
  const [queued, setQueued] = useState<string[]>([]);
  const download = usePackDownload();

  const valid = start !== "" && goal !== "" && start !== goal;

  async function suggest() {
    setBusy(true);
    setError(null);
    setRoute(null);
    download.reset();
    try {
      setRoute(await services.client.routeSuggest({ start, goal, k: 5 }));
    } catch (e) {
      setError(describeError(e));
    } finally {
      setBusy(false);
    }
  }

  async function queueDoc(id: string, bytes: number) {
    const db = await services.getDb();
    if (!route) return;
    await queueReading(db, id, bytes, route);
    services.notifyPendingChanged();
    setQueued((q) => [...q, id]);
  }

  async function downloadRoute() {
    if (!route) return;
    // Plan the route's essentials; the decision id of the route suggestion is the plan identity.
    const bytes = route.essentials.reduce((n, id) => n + (PERU_CATALOG.find((c) => c.id === id)?.bytes ?? 0), 0);
    await download.start(
      {
        decision_id: route.decision_id,
        release_id: route.release_id,
        rl_pack: { doc_ids: route.essentials, bytes_used: bytes },
        greedy_baseline: { doc_ids: route.essentials, bytes_used: bytes },
        metrics_comparison: {},
      },
      "Guided Route",
      route,
    );
  }

  const title = (id: string) => PERU_CATALOG.find((c) => c.id === id)?.title ?? id;
  const select = "min-h-12 w-full min-w-0 rounded-card border border-subtle bg-card px-3 text-base";

  return (
    <section className="flex flex-col gap-3" aria-labelledby="route-heading">
      <h2 id="route-heading" className="text-lg font-semibold">
        Guided Route
      </h2>
      <Card>
        <label className="flex flex-col gap-1 text-sm font-medium">
          Start
          <select className={select} value={start} onChange={(e) => setStart(e.target.value)}>
            <option value="">Choose an article</option>
            {PERU_CATALOG.map((c) => (
              <option key={c.id} value={c.id}>
                {c.title}
              </option>
            ))}
          </select>
        </label>
        <label className="flex flex-col gap-1 text-sm font-medium">
          Goal
          <select className={select} value={goal} onChange={(e) => setGoal(e.target.value)}>
            <option value="">Choose an article</option>
            {PERU_CATALOG.map((c) => (
              <option key={c.id} value={c.id}>
                {c.title}
              </option>
            ))}
          </select>
        </label>
        {start !== "" && start === goal && <span className="text-sm text-muted">Choose a different start and goal.</span>}
        <Button variant="primary" onClick={() => void suggest()} disabled={!valid || !isOnline || busy}>
          <Route aria-hidden="true" size={20} />
          Suggest Route
        </Button>
        {!isOnline && <span className="text-sm text-muted">Requires Internet</span>}
      </Card>
      {busy && <StateNotice kind="loading" title="Finding a route…" />}
      {error && <StateNotice kind="error" title="No route">{error}</StateNotice>}
      {route && (
        <Card>
          <h3 className="font-semibold">Essential readings</h3>
          <ul className="flex flex-wrap gap-2">
            {route.essentials.map((id) => (
              <li key={id}>
                <StatusBadge tone="ready">{title(id)}</StatusBadge>
              </li>
            ))}
          </ul>
          {route.suggestions.length > 0 && <h3 className="font-semibold">Suggested next</h3>}
          <ul className="flex flex-col gap-2">
            {route.suggestions.map((s) => (
              <li key={s.id} className="flex min-w-0 flex-wrap items-center justify-between gap-2">
                <span className="min-w-0 break-words">
                  <span className="font-medium">{title(s.id)}</span> <span className="text-sm text-muted">{formatBytes(s.bytes)}</span>
                </span>
                <button
                  type="button"
                  className={buttonClass("secondary")}
                  disabled={queued.includes(s.id)}
                  onClick={() => void queueDoc(s.id, s.bytes)}
                >
                  {queued.includes(s.id) ? "Saved to Pending" : "Save to Pending Queue"}
                </button>
              </li>
            ))}
          </ul>
          <DownloadPanel state={download.state} online={isOnline} onDownload={() => void downloadRoute()} />
        </Card>
      )}
    </section>
  );
}

export function ExplorePage() {
  return (
    <div className="flex min-w-0 flex-col gap-6">
      <PageHeader title="Explore" lede="Search what you saved, pick a topic or plan a route, then keep a light pack for offline study." />
      <section className="flex flex-col gap-3" aria-labelledby="local-heading">
        <h2 id="local-heading" className="text-lg font-semibold">
          Search Local Library
        </h2>
        <p className="text-sm text-muted">Searches only the readings saved on this device. Your text never leaves it.</p>
        <LocalSearch />
      </section>
      <section className="flex flex-col gap-3" aria-labelledby="topic-heading">
        <h2 id="topic-heading" className="text-lg font-semibold">
          Search by Topic
        </h2>
        <TopicList />
      </section>
      <GuidedRoute />
      <AddCoursePdf />
    </div>
  );
}
