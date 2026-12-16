/** One manifest entry as served by `POST /api/pack/download`. */
export interface ManifestFile {
  doc_id: string;
  sha256: string;
  bytes: number;
}

const encoder = new TextEncoder();

/** SHA-256 of raw bytes as lowercase hex (same encoding as Python `hexdigest()`). */
export async function sha256Hex(bytes: Uint8Array): Promise<string> {
  const digest = await crypto.subtle.digest("SHA-256", bytes as BufferSource);
  return Array.from(new Uint8Array(digest), (b) => b.toString(16).padStart(2, "0")).join("");
}

/** SHA-256 over the UTF-8 bytes of `text`, the backend's per-file `sha256` (`content_md`). */
export function sha256OfText(text: string): Promise<string> {
  return sha256Hex(encoder.encode(text));
}

/** Byte length of `text` once UTF-8 encoded, the backend's per-file `bytes`. */
export function utf8ByteLength(text: string): number {
  return encoder.encode(text).length;
}

function compareCodePoints(a: string, b: string): number {
  const ca = Array.from(a);
  const cb = Array.from(b);
  const n = Math.min(ca.length, cb.length);
  for (let i = 0; i < n; i++) {
    const d = ca[i].codePointAt(0)! - cb[i].codePointAt(0)!;
    if (d !== 0) return d;
  }
  return ca.length - cb.length;
}

/** Python `json.dumps(..., ensure_ascii=True)` escapes every non-ASCII UTF-16 unit as \\uXXXX. */
function asciiEscape(json: string): string {
  return json.replace(/[\u0080-￿]/g, (c) => `\\u${c.charCodeAt(0).toString(16).padStart(4, "0")}`);
}

/**
 * `manifest_sha256` exactly as backend/app/services/pack.py builds it: files ordered by
 * doc_id, objects with sorted keys, compact separators, ASCII-escaped JSON, hashed as UTF-8.
 */
export function manifestSha256(files: readonly ManifestFile[]): Promise<string> {
  const ordered = [...files].sort((a, b) => compareCodePoints(a.doc_id, b.doc_id));
  const json = JSON.stringify(ordered.map((f) => ({ bytes: f.bytes, doc_id: f.doc_id, sha256: f.sha256 })));
  return sha256OfText(asciiEscape(json));
}
