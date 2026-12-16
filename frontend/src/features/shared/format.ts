/** Human size with one decimal in KB below 1 MB, MB above. */
export function formatBytes(bytes: number): string {
  if (bytes < 1000) return `${bytes} B`;
  if (bytes < 1_000_000) return `${(bytes / 1000).toFixed(1)} KB`;
  return `${(bytes / 1_000_000).toFixed(1)} MB`;
}

/** Approximate reading time; ~1,500 bytes of plain text per minute. */
export function readingMinutes(bytes: number): number {
  return Math.max(1, Math.round(bytes / 1500));
}

const SOURCE_LABELS: Record<string, string> = {
  wikipedia: "Wikipedia",
  wikibooks: "Wikibooks",
  arxiv: "arXiv",
  alicia: "ALICIA",
  la_referencia: "La Referencia",
  doaj: "DOAJ",
  crossref: "Crossref",
};

export function sourceLabel(source: string): string {
  return SOURCE_LABELS[source] ?? source;
}
