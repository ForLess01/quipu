import { Search } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Link } from "react-router-dom";

import { useServices } from "../../app/services";
import { Button } from "../../components/Button";
import { StateNotice } from "../../components/StateNotice";
import { searchLocal, type LocalHit } from "../../offline";
import { findPackForDoc } from "./library";
import { sourceLabel } from "./format";

interface Found extends LocalHit {
  packId: string;
}

/** On-device search over saved readings: the query never leaves this component and the device. */
export function LocalSearch() {
  const services = useServices();
  const [query, setQuery] = useState("");
  const [hits, setHits] = useState<Found[] | null>(null);

  async function submit(event: FormEvent) {
    event.preventDefault();
    const db = await services.getDb();
    const ranked = await searchLocal(db, query, { limit: 10 });
    const found: Found[] = [];
    for (const hit of ranked) {
      const pack = await findPackForDoc(db, hit.doc_id);
      if (pack) found.push({ ...hit, packId: pack.pack_id });
    }
    setHits(found);
  }

  return (
    <div className="flex flex-col gap-3">
      <form role="search" onSubmit={submit} className="flex flex-col gap-2 sm:flex-row">
        <input
          type="search"
          aria-label="Search saved readings"
          placeholder="Search saved readings"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          autoComplete="off"
          className="min-h-12 min-w-0 flex-1 rounded-card border border-subtle bg-card px-4 text-base"
        />
        <Button type="submit" variant="primary">
          <Search aria-hidden="true" size={20} />
          Search
        </Button>
      </form>
      {hits && hits.length === 0 && <StateNotice kind="empty" title="No saved readings match your search." />}
      {hits && hits.length > 0 && (
        <ul className="flex flex-col gap-2">
          {hits.map((h) => (
            <li key={h.doc_id}>
              <Link
                to={`/reader/${encodeURIComponent(h.packId)}/${encodeURIComponent(h.doc_id)}`}
                className="flex min-h-12 min-w-0 flex-col justify-center rounded-card border border-subtle bg-card px-4 py-2"
              >
                <span className="break-words font-medium">{h.title}</span>
                <span className="text-sm text-muted">
                  {sourceLabel(h.source)} · {h.lang.toUpperCase()}
                </span>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
