import { Ban, CheckCircle2, Pin } from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import { useParams } from "react-router-dom";

import { TOPIC_IDS, TOPICS, type PackPlanResponse, type SearchResponse, type TopicId } from "../../api";
import { useOnlineStatus } from "../../app/useOnlineStatus";
import { useServices } from "../../app/services";
import { Button } from "../../components/Button";
import { Card } from "../../components/Card";
import { PageHeader } from "../../components/PageHeader";
import { StateNotice } from "../../components/StateNotice";
import { StatusBadge } from "../../components/StatusBadge";
import { enqueue } from "../../offline";
import { DEFAULT_BUDGET_BYTES, defaultFilters, isTopicId } from "../shared/constants";
import { DownloadPanel } from "../shared/DownloadPanel";
import { describeError } from "../shared/errors";
import { formatBytes, readingMinutes, sourceLabel } from "../shared/format";
import { planFor } from "../shared/pipeline";
import { usePackDownload } from "../shared/usePackDownload";
import { AiInspector } from "./AiInspector";
import { PlannerLoading } from "./PlannerLoading";

const plural = (n: number, one: string, many: string) => `${n} ${n === 1 ? one : many}`;

const MODE_BADGE: Record<SearchResponse["source_mode"], string | null> = {
  live: null,
  partial_fallback: "Online · Partial Results",
  cached_fallback: "Cached Snapshot Fallback",
};

function PlannerContent({ topicId }: { topicId: TopicId }) {
  const services = useServices();
  const { isOnline } = useOnlineStatus();
  const download = usePackDownload();
  const [search, setSearch] = useState<SearchResponse | null>(null);
  const [plan, setPlan] = useState<PackPlanResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [pinned, setPinned] = useState<string[]>([]);
  const [removed, setRemoved] = useState<string[]>([]);
  const [chip, setChip] = useState<number | null>(null);
  const [inspector, setInspector] = useState(false);
  const [queued, setQueued] = useState(false);
  const planToken = useRef(0);
  // One request per topic: the loading state names exactly the sources it asks.
  const request = useMemo(() => ({ topic_id: topicId, ...defaultFilters() }), [topicId]);

  useEffect(() => {
    if (!isOnline) {
      setLoading(false);
      return;
    }
    let cancelled = false;
    setLoading(true);
    setError(null);
    services.client
      .search(request as never)
      .then(async (result) => {
        if (cancelled) return;
        setSearch(result);
        if (result.docs.length > 0) setPlan(await planFor(services.client, result));
      })
      .catch((e: unknown) => !cancelled && setError(describeError(e)))
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, [request, isOnline, services]);

  async function replan(nextPinned: string[], nextRemoved: string[]) {
    if (!search) return;
    setPinned(nextPinned);
    setRemoved(nextRemoved);
    download.reset();
    const mine = ++planToken.current;
    try {
      const next = await planFor(services.client, search, { pinned: nextPinned, removed: nextRemoved });
      if (mine === planToken.current) {
        setPlan(next);
        setError(null);
      }
    } catch (e) {
      if (mine === planToken.current) setError(describeError(e));
    }
  }

  const pin = (id: string) =>
    void replan(pinned.includes(id) ? pinned.filter((p) => p !== id) : [...pinned, id], removed.filter((r) => r !== id));
  const exclude = (id: string) =>
    void replan(pinned.filter((p) => p !== id), removed.includes(id) ? removed.filter((r) => r !== id) : [...removed, id]);

  async function saveTopic() {
    const db = await services.getDb();
    await enqueue(db, { kind: "topic", item_id: topicId, estimated_bytes: 0, filters: defaultFilters() });
    services.notifyPendingChanged();
    setQueued(true);
  }

  const inPack = useMemo(() => new Set(plan?.rl_pack.doc_ids ?? []), [plan]);

  if (!isOnline && !search) {
    return (
      <StateNotice
        kind="offline"
        title="Requires Internet"
        action={
          queued ? (
            <StatusBadge tone="pending">Saved to Pending</StatusBadge>
          ) : (
            <Button onClick={() => void saveTopic()}>Save Topic to Pending</Button>
          )
        }
      >
        Planning a pack needs a connection. You can save this topic to Pending and download it when you are back online.
      </StateNotice>
    );
  }
  if (loading) return <PlannerLoading sources={request.sources} />;
  if (error && !search) return <StateNotice kind="error" title="Could not plan this pack">{error}</StateNotice>;
  if (!search || search.docs.length === 0) {
    return <StateNotice kind="empty" title="No readings found for this topic." />;
  }

  const docs = search.docs.filter((d) => chip === null || d.topic_index === chip);
  const used = plan?.rl_pack.bytes_used ?? 0;
  const packDocs = search.docs.filter((d) => inPack.has(d.doc_id));
  const sources = new Set(packDocs.map((d) => d.source)).size;
  const summary = plan
    ? `${plural(plan.rl_pack.doc_ids.length, "reading", "readings")} · ${plural(search.nmf_topics.length, "subtopic", "subtopics")} · ~${readingMinutes(used)} min · ${plural(sources, "source", "sources")}`
    : "";
  const badge = MODE_BADGE[search.source_mode];

  return (
    <div className={`grid min-w-0 gap-6 ${inspector ? "lg:grid-cols-2" : ""}`}>
      <div className="flex min-w-0 flex-col gap-4">
        <div className="flex flex-wrap items-center gap-2">
          {badge && <StatusBadge tone="pending">{badge}</StatusBadge>}
        </div>
        {error && <StateNotice kind="error" title="Could not update the plan">{error}</StateNotice>}
        {plan && <p className="tabular font-medium">{summary}</p>}

        <div className="flex flex-wrap gap-2" role="group" aria-label="Subtopics covered">
          {search.nmf_topics.map((t) => (
            <button
              key={t.topic_index}
              type="button"
              aria-pressed={chip === t.topic_index}
              onClick={() => setChip(chip === t.topic_index ? null : t.topic_index)}
              className={`min-h-12 rounded-badge border px-4 text-sm font-medium ${chip === t.topic_index ? "border-brand bg-brand/10 text-brand" : "border-subtle bg-card"}`}
            >
              {t.top_words.slice(0, 2).join(" · ")}
            </button>
          ))}
        </div>

        <ul className="flex flex-col gap-3">
          {docs.map((d) => (
            <li key={d.doc_id}>
              <Card>
                <div className="flex min-w-0 flex-wrap items-center gap-2">
                  <span className="min-w-0 break-words font-medium">{d.title}</span>
                  <span className="rounded-badge border border-subtle px-2 text-xs font-medium">{d.lang.toUpperCase()}</span>
                </div>
                <span className="text-sm text-muted">
                  {sourceLabel(d.source)} · {formatBytes(d.bytes)}
                </span>
                <div className="flex flex-wrap items-center gap-2">
                  {pinned.includes(d.doc_id) && <StatusBadge tone="ready" icon={Pin}>Pinned</StatusBadge>}
                  {removed.includes(d.doc_id) && <StatusBadge tone="danger" icon={Ban}>Excluded</StatusBadge>}
                  {inPack.has(d.doc_id) && <StatusBadge tone="ready" icon={CheckCircle2}>In pack</StatusBadge>}
                </div>
                <div className="flex flex-wrap gap-2">
                  <Button onClick={() => pin(d.doc_id)}>{pinned.includes(d.doc_id) ? "Unpin" : "Pin as Essential"}</Button>
                  <Button onClick={() => exclude(d.doc_id)}>{removed.includes(d.doc_id) ? "Include" : "Exclude"}</Button>
                </div>
              </Card>
            </li>
          ))}
        </ul>

        <Card>
          <span className="tabular text-sm font-medium" aria-label="Storage used">
            {formatBytes(used)} / {formatBytes(DEFAULT_BUDGET_BYTES)}
          </span>
          <div
            role="meter"
            aria-label="Pack storage"
            aria-valuemin={0}
            aria-valuemax={DEFAULT_BUDGET_BYTES}
            aria-valuenow={used}
            className="h-2 overflow-hidden rounded-badge bg-subtle"
          >
            <div className="h-full rounded-badge bg-brand" style={{ width: `${Math.min(100, (used / DEFAULT_BUDGET_BYTES) * 100)}%` }} />
          </div>
        </Card>

        <Button aria-pressed={inspector} onClick={() => setInspector(!inspector)}>
          {inspector ? "AI Inspector: ON" : "AI Inspector: OFF"}
        </Button>

        <div className="sticky bottom-2 z-(--z-sticky) rounded-card border border-subtle bg-canvas p-2 lg:static">
          <DownloadPanel
            state={download.state}
            online={isOnline}
            disabled={!plan}
            onDownload={() => plan && void download.start(plan, TOPICS[topicId].label)}
          />
        </div>
      </div>

      {inspector && plan && (
        <AiInspector search={search} plan={plan} onCollapse={() => setInspector(false)} />
      )}
    </div>
  );
}

export function PlannerPage() {
  const { queryId } = useParams();
  return (
    <div className="flex min-w-0 flex-col gap-4">
      <PageHeader title="Study Pack Planner" />
      {isTopicId(queryId, TOPIC_IDS) ? (
        <>
          <h2 className="text-lg font-semibold">{TOPICS[queryId].label}</h2>
          <PlannerContent key={queryId} topicId={queryId} />
        </>
      ) : (
        <StateNotice kind="error" title="Unknown topic">
          Pick one of the topics from Explore.
        </StateNotice>
      )}
    </div>
  );
}
