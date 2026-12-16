import type { IDBPDatabase } from "idb";

import { deleteOfflineDb, openOfflineDb, type OfflineDbSchema } from "../offline/db";

let counter = 0;
const opened: Array<{ env: string; db: IDBPDatabase<OfflineDbSchema> }> = [];

/** Returns an environment name unused by any earlier test in this worker. */
export function freshEnv(prefix = "t"): string {
  counter += 1;
  return `${prefix}-${counter}`;
}

/** Opens a database for a fresh environment and registers it for cleanup. */
export async function openFresh(env: string = freshEnv()): Promise<IDBPDatabase<OfflineDbSchema>> {
  const db = await openOfflineDb(env);
  opened.push({ env, db });
  return db;
}

/** Closes and deletes every database opened through `openFresh`. */
export async function cleanupDbs(): Promise<void> {
  while (opened.length) {
    const { env, db } = opened.pop()!;
    db.close();
    await deleteOfflineDb(env);
  }
}
