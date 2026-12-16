import { Trash2 } from "lucide-react";
import { useState } from "react";

import { useServices } from "../../app/services";
import { Button } from "../../components/Button";
import { Card } from "../../components/Card";
import { addNote, deleteNote, listNotes } from "../../offline";
import { useAsyncData } from "../shared/useAsyncData";

/** Study Notes: stored only in IndexedDB on this device; no network code touches this panel. */
export function StudyNotes({ docId }: { docId: string }) {
  const services = useServices();
  const [body, setBody] = useState("");
  const { state, reload } = useAsyncData(async () => listNotes(await services.getDb(), docId), [docId, services]);

  async function save() {
    const text = body.trim();
    if (!text) return;
    await addNote(await services.getDb(), docId, text);
    setBody("");
    reload();
  }

  async function remove(id: string) {
    await deleteNote(await services.getDb(), id);
    reload();
  }

  const notes = state.status === "ready" ? state.data : [];
  return (
    <Card aria-label="Study Notes" role="region">
      <h3 className="font-semibold">Study Notes</h3>
      <p className="text-sm text-muted">Saved only on this device.</p>
      <textarea
        aria-label="Write a study note"
        value={body}
        onChange={(e) => setBody(e.target.value)}
        rows={3}
        className="min-h-24 w-full min-w-0 rounded-card border border-subtle bg-canvas p-3 text-base"
      />
      <Button variant="primary" onClick={() => void save()} disabled={body.trim() === ""}>
        Save Note
      </Button>
      {state.status === "ready" && notes.length === 0 && <p className="text-sm text-muted">No notes yet.</p>}
      <ul className="flex flex-col gap-2">
        {notes.map((n) => (
          <li key={n.note_id} className="flex min-w-0 items-start justify-between gap-2 rounded-card border border-subtle p-3">
            <p className="min-w-0 whitespace-pre-wrap break-words">{n.body}</p>
            <Button aria-label="Delete note" onClick={() => void remove(n.note_id)}>
              <Trash2 aria-hidden="true" size={18} />
            </Button>
          </li>
        ))}
      </ul>
    </Card>
  );
}
