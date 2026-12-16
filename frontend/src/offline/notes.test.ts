import { afterEach, describe, expect, it, vi } from "vitest";

import { cleanupDbs, freshEnv, openFresh } from "../test/offlineDb";
import { openOfflineDb } from "./db";
import { addNote, deleteNote, listNotes, updateNote } from "./notes";

afterEach(() => {
  cleanupDbs();
  vi.unstubAllGlobals();
});

describe("study notes", () => {
  it("creates, lists per document, updates and deletes", async () => {
    const db = await openFresh();
    const a = await addNote(db, "doc:1", "first note", () => new Date("2026-12-16T10:00:00Z"));
    await addNote(db, "doc:2", "other doc");
    expect(a.note_id).toBeTruthy();
    expect((await listNotes(db, "doc:1")).map((n) => n.body)).toEqual(["first note"]);

    const updated = await updateNote(db, a.note_id, "edited", () => new Date("2026-12-17T10:00:00Z"));
    expect(updated.body).toBe("edited");
    expect(updated.updated_at).toBe("2026-12-17T10:00:00.000Z");
    expect((await listNotes(db, "doc:1"))[0].body).toBe("edited");

    await deleteNote(db, a.note_id);
    expect(await listNotes(db, "doc:1")).toEqual([]);
    expect(await listNotes(db, "doc:2")).toHaveLength(1);
  });

  it("fails to update a note that does not exist", async () => {
    const db = await openFresh();
    await expect(updateNote(db, "missing", "x")).rejects.toThrow();
  });

  it("survives closing and reopening the database", async () => {
    const env = freshEnv();
    const db = await openFresh(env);
    await addNote(db, "doc:1", "persistent study note");
    db.close();
    const reopened = await openOfflineDb(env);
    expect((await listNotes(reopened, "doc:1"))[0].body).toBe("persistent study note");
    reopened.close();
  });

  it("never touches the network", async () => {
    const spy = vi.fn();
    vi.stubGlobal("fetch", spy);
    const db = await openFresh();
    const n = await addNote(db, "doc:1", "private thoughts");
    await updateNote(db, n.note_id, "more private thoughts");
    await listNotes(db, "doc:1");
    await deleteNote(db, n.note_id);
    expect(spy).not.toHaveBeenCalled();
  });
});
