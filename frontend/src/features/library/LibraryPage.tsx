import { AlertTriangle, CheckCircle2, ShieldAlert, ShieldCheck } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";

import { useServices } from "../../app/services";
import { Button, LinkButton } from "../../components/Button";
import { Card } from "../../components/Card";
import { StateNotice } from "../../components/StateNotice";
import { StatusBadge } from "../../components/StatusBadge";
import { verifyPackIntegrity, type DocumentRecord, type PackIntegrityReport, type PackRecord } from "../../offline";
import { describeError } from "../shared/errors";
import { formatBytes, sourceLabel } from "../shared/format";
import { LocalSearch } from "../shared/LocalSearch";
import { MyPdfs } from "./MyPdfs";
import { useAsyncData } from "../shared/useAsyncData";
import { PageHeader } from "../../components/PageHeader";

interface PackView {
  pack: PackRecord;
  docs: DocumentRecord[];
}

function PackCard({ view }: { view: PackView }) {
  const services = useServices();
  const { pack, docs } = view;
  const [report, setReport] = useState<PackIntegrityReport | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const ready = pack.status === "ready";

  async function verify() {
    setBusy(true);
    setError(null);
    try {
      setReport(await verifyPackIntegrity(await services.getDb(), pack.pack_id));
    } catch (e) {
      setError(describeError(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <li>
      <Card>
        <div className="flex min-w-0 flex-wrap items-center justify-between gap-2">
          <h2 className="min-w-0 break-words text-lg font-semibold">{pack.title}</h2>
          {ready && report && !report.ok ? (
            <StatusBadge tone="danger" icon={AlertTriangle}>Not valid</StatusBadge>
          ) : ready ? (
            <StatusBadge tone="ready" icon={CheckCircle2}>Ready Offline</StatusBadge>
          ) : (
            <StatusBadge tone="danger" icon={AlertTriangle}>Incomplete download</StatusBadge>
          )}
        </div>
        <span className="tabular text-sm text-muted">
          {pack.doc_ids.length} readings · {formatBytes(pack.total_bytes)}
        </span>
        {!ready && (
          <p className="text-sm text-muted">
            This download did not finish, so nothing in it can be read. Download the pack again from Explore.
          </p>
        )}
        {ready && (
          <>
            <ul className="flex flex-col gap-2">
              {docs.map((d) => (
                <li key={d.doc_id}>
                  <Link
                    to={`/reader/${encodeURIComponent(pack.pack_id)}/${encodeURIComponent(d.doc_id)}`}
                    className="flex min-h-12 min-w-0 flex-col justify-center rounded-card border border-subtle px-3 py-2"
                  >
                    <span className="break-words font-medium">{d.title}</span>
                    <span className="text-sm text-muted">
                      {sourceLabel(d.source)} · {d.lang.toUpperCase()} · {formatBytes(d.bytes)}
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
            <Button onClick={() => void verify()} disabled={busy}>
              Verify Integrity (SHA-256)
            </Button>
            {report && report.ok && (
              <StatusBadge tone="ready" icon={ShieldCheck}>Integrity verified</StatusBadge>
            )}
            {report && !report.ok && (
              <div role="alert" className="flex flex-col gap-1">
                <StatusBadge tone="danger" icon={ShieldAlert}>Integrity Mismatch</StatusBadge>
                <ul className="text-sm text-muted">
                  {report.documents
                    .filter((d) => !d.ok)
                    .map((d) => (
                      <li key={d.doc_id} className="break-words">
                        {docs.find((x) => x.doc_id === d.doc_id)?.title ?? d.doc_id}: {d.reason === "missing" ? "missing" : "does not match its checksum"}
                      </li>
                    ))}
                </ul>
              </div>
            )}
            {error && <StateNotice kind="error" title="Verification failed">{error}</StateNotice>}
          </>
        )}
      </Card>
    </li>
  );
}

export function LibraryPage() {
  const services = useServices();
  const { state } = useAsyncData<PackView[]>(async () => {
    const db = await services.getDb();
    const packs = (await db.getAll("packs")).sort(
      (a, b) => b.created_at.localeCompare(a.created_at) || a.pack_id.localeCompare(b.pack_id),
    );
    const views: PackView[] = [];
    for (const pack of packs) {
      const docs: DocumentRecord[] = [];
      if (pack.status === "ready") {
        for (const id of pack.doc_ids) {
          const d = await db.get("documents", id);
          if (d) docs.push(d);
        }
      }
      views.push({ pack, docs });
    }
    return views;
  }, [services]);

  return (
    <div className="flex min-w-0 flex-col gap-4">
      <PageHeader title="Library" lede="Everything saved on this device. It opens without a connection." />
      <section aria-labelledby="lib-search" className="flex flex-col gap-2">
        <h2 id="lib-search" className="text-lg font-semibold">Search Local Library</h2>
        <LocalSearch />
      </section>
      {state.status === "loading" && <StateNotice kind="loading" title="Loading your library…" />}
      {state.status === "error" && <StateNotice kind="error" title="Could not open your library">{describeError(state.error)}</StateNotice>}
      {state.status === "ready" && state.data.length === 0 && (
        <StateNotice
          kind="empty"
          title="No saved packs yet."
          action={<LinkButton to="/explore">Explore topics</LinkButton>}
        >
          Download a pack and it will be readable here, even without Internet.
        </StateNotice>
      )}
      {state.status === "ready" && state.data.length > 0 && (
        <ul className="flex flex-col gap-3">
          {state.data.map((v) => (
            <PackCard key={v.pack.pack_id} view={v} />
          ))}
        </ul>
      )}
      <MyPdfs />
    </div>
  );
}
