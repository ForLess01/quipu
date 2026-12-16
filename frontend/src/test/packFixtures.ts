import type { PackDownloadResponse, PackFile } from "../api/client";
import { manifestSha256, sha256OfText, utf8ByteLength } from "../offline/sha256";

/** Builds a pack file whose hash and size match its content, like the backend does. */
export async function makeFile(doc_id: string, content_md: string, extra: Partial<PackFile> = {}): Promise<PackFile> {
  return {
    doc_id,
    title: `Title of ${doc_id}`,
    source: "wikipedia",
    lang: "en",
    content_md,
    links: [],
    sha256: await sha256OfText(content_md),
    bytes: utf8ByteLength(content_md),
    attribution_url: `https://example.test/${doc_id}`,
    ...extra,
  };
}

/** Builds a complete, internally consistent `/api/pack/download` response. */
export async function makePack(
  pack_id: string,
  files: Array<[string, string]>,
): Promise<PackDownloadResponse> {
  const built = await Promise.all(files.map(([id, md]) => makeFile(id, md)));
  return {
    pack_id,
    manifest_sha256: await manifestSha256(built),
    total_bytes: built.reduce((n, f) => n + f.bytes, 0),
    files: built,
  };
}
