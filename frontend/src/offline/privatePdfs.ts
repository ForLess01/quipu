/**
 * Private course PDFs: stored as files in the Origin Private File System under
 * `private-pdfs/<env>/`, never in IndexedDB and never sent anywhere (S10, docs/13:97).
 * The only text kept next to the bytes is the file name the student chose.
 */
import { assertPdf } from "../api/client";
import { QUOTA_SAFETY_FACTOR, QuotaExceededError } from "./packDownloader";

/** Minimal OPFS surface used here; the real handles satisfy it structurally. */
export interface PdfWritable {
  write(data: Blob | string): Promise<void>;
  close(): Promise<void>;
}
export interface PdfFileHandle {
  readonly kind: "file";
  getFile(): Promise<File>;
  createWritable(): Promise<PdfWritable>;
}
export interface PdfDirectory {
  readonly kind: "directory";
  getDirectoryHandle(name: string, options?: { create?: boolean }): Promise<PdfDirectory>;
  getFileHandle(name: string, options?: { create?: boolean }): Promise<PdfFileHandle>;
  removeEntry(name: string): Promise<void>;
  entries(): AsyncIterable<[string, PdfFileHandle | PdfDirectory]>;
}

/** Where the files live and how much room is left; injectable so tests need no real OPFS. */
export interface PdfStorage {
  getRoot(): Promise<PdfDirectory>;
  estimate(): Promise<{ quota?: number; usage?: number }>;
}

export interface PrivatePdf {
  id: string;
  name: string;
  bytes: number;
  /** ISO timestamp of when it was saved. */
  savedAt: string;
}

export interface PrivatePdfStore {
  /** False when the browser has no private file system. */
  readonly supported: boolean;
  save(file: Blob, name: string): Promise<PrivatePdf>;
  /** Newest first; an unsupported browser lists nothing. */
  list(): Promise<PrivatePdf[]>;
  open(id: string): Promise<Blob>;
  remove(id: string): Promise<void>;
}

export interface PrivatePdfOptions {
  /** `null` forces "unsupported"; omitted means the browser's own OPFS when present. */
  storage?: PdfStorage | null;
  now?: () => Date;
}

/** The browser cannot keep private files (no Origin Private File System). */
export class PrivatePdfUnsupportedError extends Error {
  constructor() {
    super("Private PDFs are not supported in this browser");
    this.name = "PrivatePdfUnsupportedError";
  }
}

const ROOT_DIR = "private-pdfs";
const ID_PATTERN = /^[a-z0-9-]{1,64}$/;
const MAX_NAME_LENGTH = 200;

function browserStorage(): PdfStorage | null {
  if (typeof navigator === "undefined") return null;
  const storage = navigator.storage as
    | (StorageManager & { getDirectory?: () => Promise<unknown> })
    | undefined;
  if (!storage || typeof storage.getDirectory !== "function") return null;
  return {
    getRoot: () => storage.getDirectory!() as Promise<PdfDirectory>,
    estimate: () => storage.estimate(),
  };
}

function cleanName(name: string): string {
  const base = name.split(/[\\/]/).pop() ?? "";
  const trimmed = base.replace(/[\u0000-\u001f]/g, "").trim().slice(0, MAX_NAME_LENGTH);
  return trimmed || "Course PDF.pdf";
}

function envDir(env: string): string {
  return env.replace(/[^A-Za-z0-9_-]/g, "_") || "default";
}

function isNotFound(error: unknown): boolean {
  return error instanceof DOMException && error.name === "NotFoundError";
}

function newId(): string {
  const bytes = new Uint8Array(8);
  crypto.getRandomValues(bytes);
  return Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
}

export function createPrivatePdfStore(env: string, options: PrivatePdfOptions = {}): PrivatePdfStore {
  const storage = options.storage === undefined ? browserStorage() : options.storage;
  const now = options.now ?? (() => new Date());

  async function directory(create: boolean): Promise<PdfDirectory> {
    if (!storage) throw new PrivatePdfUnsupportedError();
    const root = await storage.getRoot();
    const parent = await root.getDirectoryHandle(ROOT_DIR, { create });
    return parent.getDirectoryHandle(envDir(env), { create });
  }

  async function writeFile(dir: PdfDirectory, name: string, data: Blob | string): Promise<void> {
    const handle = await dir.getFileHandle(name, { create: true });
    const writable = await handle.createWritable();
    await writable.write(data);
    await writable.close();
  }

  async function assertRoom(size: number): Promise<void> {
    const { quota, usage } = await storage!.estimate();
    if (typeof quota !== "number") return;
    const available = quota - (usage ?? 0);
    if (size > available * QUOTA_SAFETY_FACTOR) throw new QuotaExceededError(size, available);
  }

  return {
    supported: storage !== null,

    async save(file, name) {
      if (!storage) throw new PrivatePdfUnsupportedError();
      await assertPdf(file);
      await assertRoom(file.size);
      const dir = await directory(true);
      const id = newId();
      const record: PrivatePdf = { id, name: cleanName(name), bytes: file.size, savedAt: now().toISOString() };
      await writeFile(dir, `${id}.pdf`, file);
      try {
        await writeFile(dir, `${id}.json`, JSON.stringify(record));
      } catch (error) {
        await dir.removeEntry(`${id}.pdf`).catch(() => undefined);
        throw error;
      }
      return record;
    },

    async list() {
      if (!storage) return [];
      let dir: PdfDirectory;
      try {
        dir = await directory(false);
      } catch (error) {
        if (isNotFound(error)) return [];
        throw error;
      }
      const records: PrivatePdf[] = [];
      for await (const [entry, handle] of dir.entries()) {
        if (handle.kind !== "file" || !entry.endsWith(".json")) continue;
        try {
          const parsed = JSON.parse(await (await handle.getFile()).text()) as PrivatePdf;
          if (ID_PATTERN.test(parsed.id) && typeof parsed.name === "string") records.push(parsed);
        } catch {
          // A damaged entry is skipped; it never blocks the rest of the list.
        }
      }
      return records.sort((a, b) => b.savedAt.localeCompare(a.savedAt) || a.id.localeCompare(b.id));
    },

    async open(id) {
      if (!ID_PATTERN.test(id)) throw new Error("Unknown PDF");
      const dir = await directory(false);
      const file = await (await dir.getFileHandle(`${id}.pdf`)).getFile();
      return new Blob([file], { type: "application/pdf" });
    },

    async remove(id) {
      if (!ID_PATTERN.test(id)) return;
      let dir: PdfDirectory;
      try {
        dir = await directory(false);
      } catch (error) {
        if (isNotFound(error)) return;
        throw error;
      }
      for (const entry of [`${id}.json`, `${id}.pdf`]) {
        try {
          await dir.removeEntry(entry);
        } catch (error) {
          if (!isNotFound(error)) throw error;
        }
      }
    },
  };
}
