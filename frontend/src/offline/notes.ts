import type { NoteRecord, OfflineDb } from "./db";

/** Adds a Study Note to a document. Notes stay on the device and are never sent anywhere. */
export async function addNote(
  db: OfflineDb,
  docId: string,
  body: string,
  now: () => Date = () => new Date(),
): Promise<NoteRecord> {
  const note: NoteRecord = {
    note_id: crypto.randomUUID(),
    doc_id: docId,
    body,
    updated_at: now().toISOString(),
  };
  await db.put("notes", note);
  return note;
}

/** Replaces the body of an existing note. */
export async function updateNote(
  db: OfflineDb,
  noteId: string,
  body: string,
  now: () => Date = () => new Date(),
): Promise<NoteRecord> {
  const existing = await db.get("notes", noteId);
  if (!existing) throw new Error("Note not found");
  const updated: NoteRecord = { ...existing, body, updated_at: now().toISOString() };
  await db.put("notes", updated);
  return updated;
}

/** Lists the notes of one document, oldest first. */
export async function listNotes(db: OfflineDb, docId: string): Promise<NoteRecord[]> {
  const notes = await db.getAllFromIndex("notes", "by_doc_id", docId);
  return notes.sort((a, b) => a.updated_at.localeCompare(b.updated_at) || a.note_id.localeCompare(b.note_id));
}

/** Deletes a note. */
export async function deleteNote(db: OfflineDb, noteId: string): Promise<void> {
  await db.delete("notes", noteId);
}
