import { afterEach, describe, expect, it } from "vitest";

import { cleanupDbs, freshEnv, openFresh } from "../test/offlineDb";
import { DB_BASE_NAME, dbNameFor, STORE_NAMES } from "./db";

afterEach(cleanupDbs);

describe("offgrid_db_v1", () => {
  it("creates the six stores of docs/06:182-187", async () => {
    const db = await openFresh();
    expect([...db.objectStoreNames].sort()).toEqual([...STORE_NAMES].sort());
    expect([...STORE_NAMES].sort()).toEqual(
      ["app_state", "documents", "notes", "packs", "pending_queue", "telemetry_outbox"].sort(),
    );
  });

  it("uses documented key paths and indexes", async () => {
    const db = await openFresh();
    const tx = db.transaction([...STORE_NAMES], "readonly");
    expect(tx.objectStore("packs").keyPath).toBe("pack_id");
    expect(tx.objectStore("documents").keyPath).toBe("doc_id");
    expect(tx.objectStore("notes").keyPath).toBe("note_id");
    expect(tx.objectStore("notes").indexNames.contains("by_doc_id")).toBe(true);
    expect(tx.objectStore("pending_queue").keyPath).toEqual(["kind", "item_id"]);
    expect(tx.objectStore("telemetry_outbox").keyPath).toBe("event_id");
    expect(tx.objectStore("telemetry_outbox").indexNames.contains("by_created_at")).toBe(true);
    expect(tx.objectStore("app_state").keyPath).toBe("key");
    await tx.done;
  });

  it("names the database per environment so data is never shared", () => {
    expect(DB_BASE_NAME).toBe("offgrid_db_v1");
    expect(dbNameFor("demo")).not.toBe(dbNameFor("pilot"));
    expect(dbNameFor("demo").startsWith("offgrid_db_v1")).toBe(true);
  });

  it("rejects environment names that are not a plain slug", () => {
    expect(() => dbNameFor("Demo Env")).toThrow();
    expect(() => dbNameFor("")).toThrow();
  });

  it("keeps each environment's records separate", async () => {
    const a = await openFresh(freshEnv("a"));
    const b = await openFresh(freshEnv("b"));
    await a.put("app_state", { key: "consent_enabled", value: true });
    expect(await b.get("app_state", "consent_enabled")).toBeUndefined();
  });
});
