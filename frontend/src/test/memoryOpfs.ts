import type { PdfDirectory, PdfFileHandle, PdfStorage } from "../offline/privatePdfs";

/** In-memory stand-in for the Origin Private File System (jsdom has none). */
class MemFile implements PdfFileHandle {
  readonly kind = "file" as const;
  constructor(
    readonly name: string,
    private readonly files: Map<string, Blob>,
    private readonly key: string,
  ) {}
  async getFile(): Promise<File> {
    const blob = this.files.get(this.key);
    if (!blob) throw new DOMException("missing", "NotFoundError");
    return new File([blob], this.name, { type: blob.type });
  }
  async createWritable() {
    const chunks: BlobPart[] = [];
    return {
      write: async (data: Blob | string | BufferSource) => {
        chunks.push(data as BlobPart);
      },
      close: async () => {
        this.files.set(this.key, new Blob(chunks));
      },
    };
  }
}

class MemDir implements PdfDirectory {
  readonly kind = "directory" as const;
  private readonly dirs = new Map<string, MemDir>();
  private readonly names = new Set<string>();
  constructor(
    readonly name: string,
    private readonly files: Map<string, Blob>,
    private readonly path: string,
  ) {}
  async getDirectoryHandle(name: string, options?: { create?: boolean }): Promise<PdfDirectory> {
    let dir = this.dirs.get(name);
    if (!dir) {
      if (!options?.create) throw new DOMException("missing", "NotFoundError");
      dir = new MemDir(name, this.files, `${this.path}/${name}`);
      this.dirs.set(name, dir);
    }
    return dir;
  }
  async getFileHandle(name: string, options?: { create?: boolean }): Promise<PdfFileHandle> {
    const key = `${this.path}/${name}`;
    if (!this.names.has(name)) {
      if (!options?.create) throw new DOMException("missing", "NotFoundError");
      this.names.add(name);
      this.files.set(key, new Blob([]));
    }
    return new MemFile(name, this.files, key);
  }
  async removeEntry(name: string): Promise<void> {
    if (!this.names.delete(name)) throw new DOMException("missing", "NotFoundError");
    this.files.delete(`${this.path}/${name}`);
  }
  async *entries(): AsyncIterable<[string, PdfFileHandle | PdfDirectory]> {
    for (const [name, dir] of this.dirs) yield [name, dir];
    for (const name of this.names) yield [name, await this.getFileHandle(name)];
  }
}

export interface MemoryOpfs extends PdfStorage {
  /** Every stored path, for assertions about where bytes live. */
  paths(): string[];
  setQuota(quota: number, usage: number): void;
}

export function createMemoryOpfs(quota = 1_000_000_000, usage = 0): MemoryOpfs {
  const files = new Map<string, Blob>();
  const root = new MemDir("", files, "");
  let q = { quota, usage };
  return {
    getRoot: async () => root,
    estimate: async () => q,
    paths: () => [...files.keys()].sort(),
    setQuota(nextQuota, nextUsage) {
      q = { quota: nextQuota, usage: nextUsage };
    },
  };
}
