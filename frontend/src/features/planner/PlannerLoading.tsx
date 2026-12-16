import { Clock } from "lucide-react";
import { useEffect, useState } from "react";

import { QuipuLoader } from "../../components/QuipuLoader";
import { Skeleton } from "../../components/Skeleton";
import { sourceLabel } from "../shared/format";

/** After 3 s the planner says it is still waiting (docs/13:195): degraded results come in < 6 s. */
export const SLOW_SOURCES_MS = 3000;

const NAMED_SOURCES = 3;

/** "Asking Wikipedia, Wikibooks, arXiv and 4 more sources": built from the real request. */
export function askingLine(sources: readonly string[]): string {
  const names = sources.map(sourceLabel);
  if (names.length === 0) return "";
  if (names.length === 1) return `Asking ${names[0]}`;
  if (names.length <= NAMED_SOURCES) return `Asking ${names.slice(0, -1).join(", ")} and ${names[names.length - 1]}`;
  const rest = names.length - NAMED_SOURCES;
  return `Asking ${names.slice(0, NAMED_SOURCES).join(", ")} and ${rest} more ${rest === 1 ? "source" : "sources"}`;
}

/** Placeholder shaped like one result card: title, source line and the two actions. */
function SkeletonResult({ width }: { width: string }) {
  return (
    <li className="flex min-w-0 flex-col gap-3 rounded-card border border-subtle bg-card p-4">
      <Skeleton className="h-5 rounded-md" style={{ width }} />
      <Skeleton className="h-4 w-32 rounded-md" />
      <div className="flex flex-wrap gap-2">
        <Skeleton className="h-12 w-40" />
        <Skeleton className="h-12 w-24" />
      </div>
    </li>
  );
}

/**
 * Honest federated-search wait: the quipu motif, which sources are being asked (no fake
 * per-source progress), a waiting note after 3 s, and skeletons shaped like the result list.
 */
export function PlannerLoading({ sources }: { sources: readonly string[] }) {
  const [slow, setSlow] = useState(false);

  useEffect(() => {
    const timer = setTimeout(() => setSlow(true), SLOW_SOURCES_MS);
    return () => clearTimeout(timer);
  }, []);

  return (
    <div className="flex min-w-0 flex-col gap-6" aria-busy="true">
      <QuipuLoader label="Finding readings…" size="md" className="notice-enter">
        <span className="text-sm text-muted">{askingLine(sources)}</span>
        {slow && (
          <span className="notice-enter flex items-start gap-2 text-sm text-muted">
            <Clock aria-hidden="true" size={16} className="mt-0.5 shrink-0" />
            <span>Still waiting on slower sources. You will get results within 6 seconds, even if some sources do not answer.</span>
          </span>
        )}
      </QuipuLoader>
      <div aria-hidden="true" className="flex min-w-0 flex-col gap-4">
        <Skeleton className="h-5 w-64 max-w-full rounded-md" />
        <div className="flex flex-wrap gap-2">
          <Skeleton className="h-12 w-32 rounded-badge" />
          <Skeleton className="h-12 w-40 rounded-badge" />
          <Skeleton className="h-12 w-28 rounded-badge" />
        </div>
        <ul className="flex flex-col gap-3">
          <SkeletonResult width="72%" />
          <SkeletonResult width="58%" />
          <SkeletonResult width="66%" />
        </ul>
      </div>
    </div>
  );
}
