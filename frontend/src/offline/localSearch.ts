import type { OfflineDb } from "./db";

const K1 = 1.2;
const B = 0.75;
const TITLE_WEIGHT = 3;

/** One ranked saved document. `score` is for ordering only and is never persisted. */
export interface LocalHit {
  doc_id: string;
  title: string;
  source: string;
  lang: string;
  score: number;
}

export interface LocalSearchOptions {
  limit?: number;
  /** Restrict ranking to these documents (for example one pack). */
  docIds?: readonly string[];
}

/** Lowercases and removes combining marks so accented and plain forms compare equal. */
export function foldText(text: string): string {
  return text.normalize("NFD").replace(/\p{M}+/gu, "").toLowerCase();
}

/** Folded alphanumeric tokens of `text`. */
export function tokenize(text: string): string[] {
  return foldText(text).match(/[\p{L}\p{N}]+/gu) ?? [];
}

/**
 * Ranks saved documents with BM25 over title (weighted) and content. Runs entirely on the
 * device: the query is a local argument, touches no network and is written nowhere (S6).
 */
export async function searchLocal(
  db: OfflineDb,
  query: string,
  options: LocalSearchOptions = {},
): Promise<LocalHit[]> {
  const terms = [...new Set(tokenize(query))];
  if (terms.length === 0) return [];
  const allowed = options.docIds ? new Set(options.docIds) : null;
  const docs = (await db.getAll("documents")).filter((d) => !allowed || allowed.has(d.doc_id));
  if (docs.length === 0) return [];

  const indexed = docs.map((doc) => {
    const counts = new Map<string, number>();
    let length = 0;
    for (const t of tokenize(doc.title)) {
      counts.set(t, (counts.get(t) ?? 0) + TITLE_WEIGHT);
      length += TITLE_WEIGHT;
    }
    for (const t of tokenize(doc.content_md)) {
      counts.set(t, (counts.get(t) ?? 0) + 1);
      length += 1;
    }
    return { doc, counts, length };
  });
  const avgLength = indexed.reduce((n, d) => n + d.length, 0) / indexed.length || 1;

  const idf = new Map<string, number>();
  for (const term of terms) {
    const df = indexed.filter((d) => d.counts.has(term)).length;
    idf.set(term, Math.log(1 + (indexed.length - df + 0.5) / (df + 0.5)));
  }

  const hits: LocalHit[] = [];
  for (const { doc, counts, length } of indexed) {
    let score = 0;
    for (const term of terms) {
      const tf = counts.get(term);
      if (!tf) continue;
      score += idf.get(term)! * ((tf * (K1 + 1)) / (tf + K1 * (1 - B + (B * length) / avgLength)));
    }
    if (score > 0) hits.push({ doc_id: doc.doc_id, title: doc.title, source: doc.source, lang: doc.lang, score });
  }
  hits.sort((a, b) => b.score - a.score || a.doc_id.localeCompare(b.doc_id));
  return options.limit ? hits.slice(0, options.limit) : hits;
}
