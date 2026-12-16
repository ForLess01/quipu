import { describe, expect, it } from "vitest";

import { manifestSha256, sha256Hex, sha256OfText, utf8ByteLength } from "./sha256";

// Fixture computed once with the backend algorithm (backend/app/services/pack.py:
// _to_file + PackBuilderService.build) over the two contents below.
const CONTENT_A = "plain text";
const CONTENT_B = "# Alpha\nCafé niño ✓ 日本";
const FILES = [
  {
    doc_id: "wikipedia:b-ñ",
    sha256: "e58034bcbb85c66f6692bfc492bfb4b21e2dfba477498401b99015b72e986bcf",
    bytes: 30,
  },
  {
    doc_id: "arxiv:a",
    sha256: "c9ecf5e54c7b3f2640ecca21f96d4c3625a2b7935104f41c5ede29935a9e52c9",
    bytes: 10,
  },
];
const MANIFEST_SHA = "b522396ff23ae2d4d4c358624ee245d8851d75a199bc1a3506521df8631b30b8";

describe("sha256", () => {
  it("hashes the UTF-8 bytes of a file like the backend", async () => {
    expect(await sha256OfText(CONTENT_A)).toBe(FILES[1].sha256);
    expect(await sha256OfText(CONTENT_B)).toBe(FILES[0].sha256);
    expect(utf8ByteLength(CONTENT_B)).toBe(30);
  });

  it("matches the well-known empty-input digest", async () => {
    expect(await sha256Hex(new Uint8Array())).toBe(
      "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    );
  });

  it("builds manifest_sha256 exactly like the backend (sorted, compact, ASCII-escaped JSON)", async () => {
    expect(await manifestSha256(FILES)).toBe(MANIFEST_SHA);
    expect(await manifestSha256([...FILES].reverse())).toBe(MANIFEST_SHA);
  });

  it("detects a one-character change", async () => {
    expect(await sha256OfText(CONTENT_A.replace("t", "T"))).not.toBe(FILES[1].sha256);
  });
});
