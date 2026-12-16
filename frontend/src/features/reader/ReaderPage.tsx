import { ExternalLink, Link2, WifiOff } from "lucide-react";
import { useState } from "react";
import { Link, useParams } from "react-router-dom";

import { useServices } from "../../app/services";
import { Button, LinkButton } from "../../components/Button";
import { StateNotice } from "../../components/StateNotice";
import { StatusBadge } from "../../components/StatusBadge";
import { PendingValidationError, type DocumentRecord } from "../../offline";
import { PERU_CATALOG } from "../shared/constants";
import { queueReading } from "../shared/pipeline";
import { findPackForDoc } from "../shared/library";
import { sourceLabel } from "../shared/format";
import { useAsyncData } from "../shared/useAsyncData";
import { Markdown } from "./Markdown";
import { StudyNotes } from "./StudyNotes";
import { PageHeader } from "../../components/PageHeader";

interface Loaded {
  doc: DocumentRecord;
  /** link target -> pack id, for links that resolve to a saved document. */
  saved: Map<string, string>;
}

function License({ doc }: { doc: DocumentRecord }) {
  const wiki = doc.source === "wikipedia" || doc.source === "wikibooks";
  return (
    <footer className="flex flex-col gap-1 border-t border-subtle pt-3 text-sm text-muted">
      <span>
        Source: {sourceLabel(doc.source)} · {doc.lang.toUpperCase()}
      </span>
      {doc.source === "alicia" && <span>Abstract only. The full thesis is at the original record.</span>}
      {wiki && <span>Licensed under CC BY-SA 4.0.</span>}
      {doc.attribution_url && (
        <a
          href={doc.attribution_url}
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex min-h-12 min-w-0 items-center gap-2 break-all text-brand underline"
        >
          <ExternalLink aria-hidden="true" size={16} />
          {doc.attribution_url}
        </a>
      )}
      {doc.attribution_url && <span>Opening the original requires Internet.</span>}
    </footer>
  );
}

interface LinkTarget {
  label: string;
  /** Catalog link id to queue in Pending; null when the link is outside the catalog (docs/06:185). */
  itemId: string | null;
  url?: string;
}

/** Resolve only known article slugs, never arbitrary page titles. */
export function catalogLinkId(url: string): string | null {
  const m = /^https:\/\/(?:en|es)\.(?:m\.)?wikipedia\.org\/wiki\/([^?#]+)$/.exec(url);
  if (!m) return null;
  try {
    const slug = decodeURIComponent(m[1]).replace(/ /g, "_");
    return PERU_CATALOG.find(c => c.id === slug)?.id ?? null;
  } catch {
    return null;
  }
}

function OfflineLinkDialog({ target, onClose }: { target: LinkTarget; onClose: () => void }) {
  const services = useServices();
  const { packId } = useParams();
  const [message, setMessage] = useState<string | null>(null);

  async function save() {
    try {
      if (!target.itemId) return;
      await queueReading(await services.getDb(), target.itemId, 0, packId);
      services.notifyPendingChanged();
      setMessage("Saved to Pending");
    } catch (e) {
      setMessage(e instanceof PendingValidationError ? "This link cannot be queued." : "Could not save to Pending.");
    }
  }

  return (
    <div role="dialog" aria-modal="true" aria-label="Link requires Internet" className="fixed inset-0 z-20 flex items-end justify-center bg-primary/40 p-4 sm:items-center">
      <div className="flex w-full max-w-md min-w-0 flex-col gap-3 rounded-card border border-subtle bg-card p-4">
        <h3 className="font-semibold">Requires Internet</h3>
        <p className="break-words text-sm">
          “{target.label}” is not saved on this device, so it cannot open without a connection.
          {target.itemId
            ? " You can add it to Pending. Downloading requires an eligible selection."
            : " It is outside the Quipu catalog, so it cannot be queued for download."}
        </p>
        {target.url && (
          <a
            href={target.url}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex min-h-12 min-w-0 items-center gap-2 break-all text-brand underline"
          >
            <ExternalLink aria-hidden="true" size={16} />
            Open original (requires Internet)
          </a>
        )}
        {message && <p role="status" className="text-sm font-medium">{message}</p>}
        <div className="flex flex-wrap gap-2">
          {target.itemId && (
            <Button variant="primary" onClick={() => void save()}>Save to Pending Queue</Button>
          )}
          <Button onClick={onClose}>Close</Button>
        </div>
      </div>
    </div>
  );
}

export function ReaderPage() {
  const { packId, docId } = useParams();
  const services = useServices();
  const [serif, setSerif] = useState(false);
  const [dialog, setDialog] = useState<LinkTarget | null>(null);

  const { state } = useAsyncData<Loaded | null>(async () => {
    if (!docId) return null;
    const db = await services.getDb();
    const pack = packId ? await db.get("packs", packId) : undefined;
    if (!pack || pack.status !== "ready" || !pack.doc_ids.includes(docId)) return null;
    const doc = await db.get("documents", docId);
    if (!doc) return null;
    const saved = new Map<string, string>();
    for (const link of doc.links) {
      const found = await findPackForDoc(db, link);
      if (found && (await db.get("documents", link))) saved.set(link, found.pack_id);
    }
    return { doc, saved };
  }, [packId, docId, services]);

  return (
    <div className="flex min-w-0 flex-col gap-4">
      <PageHeader title="Reader" />
      {state.status === "loading" && <StateNotice kind="loading" title="Opening reading…" />}
      {state.status === "error" && <StateNotice kind="error" title="Could not open this reading" />}
      {state.status === "ready" && !state.data && (
        <StateNotice
          kind="error"
          title="This reading is not saved on this device."
          action={<LinkButton to="/library">Go to Library</LinkButton>}
        />
      )}
      {state.status === "ready" && state.data && (
        <>
          <h2 className="break-words text-xl font-semibold">{state.data.doc.title}</h2>
          <div className="flex flex-wrap gap-2" role="group" aria-label="Typeface">
            {(["Sans", "Serif"] as const).map((face) => (
              <Button key={face} aria-pressed={(face === "Serif") === serif} onClick={() => setSerif(face === "Serif")}>
                {face}
              </Button>
            ))}
          </div>
          <article
            className={`flex max-w-prose min-w-0 flex-col gap-3 ${serif ? "font-reading" : "font-sans"}`}
            style={{ lineHeight: 1.72 }}
          >
            <Markdown
              source={state.data.doc.content_md}
              onLink={(url, label) => setDialog({ label, url, itemId: catalogLinkId(url) })}
            />
          </article>
          {state.data.doc.links.length > 0 && (
            <nav aria-label="Links in this reading" className="flex max-w-prose flex-col gap-2">
              <h3 className="font-semibold">Links</h3>
              {state.data.doc.links.map((link) => {
                const target = state.data!.saved.get(link);
                return target ? (
                  <Link
                    key={link}
                    to={`/reader/${encodeURIComponent(target)}/${encodeURIComponent(link)}`}
                    className="flex min-h-12 min-w-0 items-center justify-between gap-2 rounded-card border border-subtle px-3"
                  >
                    <span className="break-all">{link}</span>
                    <StatusBadge tone="ready" icon={Link2}>Saved</StatusBadge>
                  </Link>
                ) : (
                  <button
                    key={link}
                    type="button"
                    onClick={() => setDialog({ label: link, itemId: link })}
                    className="flex min-h-12 min-w-0 items-center justify-between gap-2 rounded-card border border-subtle px-3 text-left"
                  >
                    <span className="break-all">{link}</span>
                    <StatusBadge tone="pending" icon={WifiOff}>Requires Internet</StatusBadge>
                  </button>
                );
              })}
            </nav>
          )}
          <div className="max-w-prose">
            <License doc={state.data.doc} />
          </div>
          <div className="max-w-prose">
            <StudyNotes docId={state.data.doc.doc_id} />
          </div>
        </>
      )}
      {dialog && <OfflineLinkDialog target={dialog} onClose={() => setDialog(null)} />}
    </div>
  );
}
