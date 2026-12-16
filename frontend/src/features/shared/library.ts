import type { DocumentRecord, OfflineDb, PackRecord } from "../../offline";

/** Packs whose download finished and verified; incomplete ones are never offered for reading. */
export async function listReadyPacks(db: OfflineDb): Promise<PackRecord[]> {
  const packs = await db.getAll("packs");
  return packs
    .filter((p) => p.status === "ready")
    .sort((a, b) => b.created_at.localeCompare(a.created_at) || a.pack_id.localeCompare(b.pack_id));
}

/** The ready pack that holds a document, newest first. */
export async function findPackForDoc(db: OfflineDb, docId: string): Promise<PackRecord | null> {
  return (await listReadyPacks(db)).find((p) => p.doc_ids.includes(docId)) ?? null;
}

export async function getDocument(db: OfflineDb, docId: string): Promise<DocumentRecord | undefined> {
  return db.get("documents", docId);
}
