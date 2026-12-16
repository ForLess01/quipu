import { ChevronDown, ChevronRight } from "lucide-react";
import { useState } from "react";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Scatter, ScatterChart, Tooltip, XAxis, YAxis } from "recharts";

import type { PackPlanResponse, SearchResponse } from "../../api";
import { Button } from "../../components/Button";
import { Card } from "../../components/Card";

type Tab = "compare" | "svd" | "topics";

const TABS: Array<{ id: Tab; label: string }> = [
  { id: "compare", label: "Compare" },
  { id: "svd", label: "SVD 2D" },
  { id: "topics", label: "Topics" },
];

interface Coverage {
  rl: number;
  greedy: number;
}

function coverage(value: unknown): Coverage {
  const v = (value ?? {}) as Partial<Coverage>;
  return { rl: Number(v.rl ?? 0), greedy: Number(v.greedy ?? 0) };
}

function num(value: unknown): number {
  const n = Number(value);
  return Number.isFinite(n) ? n : 0;
}

interface TreeNode {
  doc_id?: string;
  size?: number;
  distance?: number;
  children?: TreeNode[];
}

function TreeView({ node, titles, depth = 0 }: { node: TreeNode; titles: Map<string, string>; depth?: number }) {
  const [open, setOpen] = useState(depth < 1);
  if (!node.children) {
    return <li className="min-h-8 break-words py-1">{titles.get(node.doc_id ?? "") ?? node.doc_id}</li>;
  }
  return (
    <li>
      <button
        type="button"
        aria-expanded={open}
        onClick={() => setOpen(!open)}
        className="inline-flex min-h-12 items-center gap-2 text-left font-medium"
      >
        {open ? <ChevronDown aria-hidden="true" size={16} /> : <ChevronRight aria-hidden="true" size={16} />}
        Group of {node.size ?? node.children.length}
      </button>
      {open && (
        <ul className="ml-4 border-l border-subtle pl-3">
          {node.children.map((c, i) => (
            <TreeView key={i} node={c} titles={titles} depth={depth + 1} />
          ))}
        </ul>
      )}
    </li>
  );
}

interface Props {
  search: SearchResponse;
  plan: PackPlanResponse;
  onCollapse: () => void;
}

/** Evaluator view: RL vs greedy comparison, SVD map, topics and Ward tree (docs/13:142-196). */
export function AiInspector({ search, plan, onCollapse }: Props) {
  const [tab, setTab] = useState<Tab>("compare");
  const m = plan.metrics_comparison;
  const topics = coverage(m.topics_cov);
  const sources = coverage(m.sources_cov);
  const titles = new Map(search.docs.map((d) => [d.doc_id, d.title]));
  const panel = (id: Tab) => (tab === id ? "" : "hidden lg:block");
  const bars = [
    { name: "Topics", rl: topics.rl, greedy: topics.greedy },
    { name: "Sources", rl: sources.rl, greedy: sources.greedy },
  ];
  const points = search.svd_2d.map((p) => ({ x: p.x, y: p.y, title: titles.get(p.doc_id) ?? p.doc_id }));

  return (
    <aside aria-label="AI Inspector" className="flex min-w-0 flex-col gap-4">
      <div role="tablist" aria-label="Inspector views" className="flex gap-2 lg:hidden">
        {TABS.map((t) => (
          <button
            key={t.id}
            type="button"
            role="tab"
            id={`tab-${t.id}`}
            aria-selected={tab === t.id}
            aria-controls={`panel-${t.id}`}
            onClick={() => setTab(t.id)}
            className={`min-h-12 flex-1 rounded-card border px-3 font-medium ${tab === t.id ? "border-brand bg-brand/10 text-brand" : "border-subtle bg-card"}`}
          >
            {t.label}
          </button>
        ))}
      </div>

      <section id="panel-compare" role="tabpanel" aria-labelledby="tab-compare" className={panel("compare")}>
        <Card>
          <h3 className="font-semibold">Q-Learning vs Greedy Top-N</h3>
          <p className="text-sm text-muted tabular">
            Topics: {topics.rl}/{topics.greedy} · Sources: {sources.rl}/{sources.greedy} · Utility: {num(m.rl_utility).toFixed(2)} vs{" "}
            {num(m.greedy_utility).toFixed(2)} · Bytes saved: {num(m.bytes_saved)}
          </p>
          <div className="h-56 w-full min-w-0">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={bars}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="name" />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Legend />
                <Bar dataKey="rl" name="Q-Learning" fill="var(--brand-primary)" />
                <Bar dataKey="greedy" name="Greedy Top-N" fill="var(--status-pending)" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </section>

      <section id="panel-svd" role="tabpanel" aria-labelledby="tab-svd" className={panel("svd")}>
        <Card>
          <h3 className="font-semibold">Knowledge Map (SVD 2D)</h3>
          <div className="h-64 w-full min-w-0" role="img" aria-label={`Scatter plot of ${points.length} readings`}>
            <ResponsiveContainer width="100%" height="100%">
              <ScatterChart>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis type="number" dataKey="x" name="x" />
                <YAxis type="number" dataKey="y" name="y" />
                <Tooltip />
                <Scatter data={points} fill="var(--brand-primary)" />
              </ScatterChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </section>

      <section id="panel-topics" role="tabpanel" aria-labelledby="tab-topics" className={panel("topics")}>
        <Card>
          <h3 className="font-semibold">Topics (NMF top words)</h3>
          <ul className="flex flex-col gap-1 text-sm">
            {search.nmf_topics.map((t) => (
              <li key={t.topic_index} className="break-words">
                {t.top_words.join(", ")} <span className="text-muted">({t.doc_count})</span>
              </li>
            ))}
          </ul>
          <h3 className="font-semibold">Ward tree</h3>
          {search.hierarchy_tree && (search.hierarchy_tree as TreeNode).children ? (
            <ul className="text-sm">
              <TreeView node={search.hierarchy_tree as TreeNode} titles={titles} />
            </ul>
          ) : (
            <p className="text-sm text-muted">No tree for this search.</p>
          )}
        </Card>
      </section>

      <Button onClick={onCollapse}>Collapse AI Inspector</Button>
    </aside>
  );
}
