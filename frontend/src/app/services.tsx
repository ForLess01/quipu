import { createContext, useContext, type ReactNode } from "react";

import { createApiClient, type ApiClient, type EventStatus } from "../api";
import {
  createPrivatePdfStore,
  createTelemetry,
  openOfflineDb,
  type OfflineDb,
  type PrivatePdfStore,
  type Telemetry,
} from "../offline";

/** Version of this web app, shown in Settings. */
export const APP_VERSION = "0.1.0";

/** Per-status tallies of one telemetry sync, taken from the server verdicts. */
export interface SyncReport {
  sent: number;
  accepted: number;
  alreadyReceived: number;
  rejected: number;
  quarantined: number;
  skipped?: "no_consent";
}

/** Everything the screens need from the outside world; faked in tests. */
export interface Services {
  /** Lower-case environment name (`demo`, `pilot`, `prod`). */
  env: string;
  appVersion: string;
  client: ApiClient;
  getDb(): Promise<OfflineDb>;
  getTelemetry(): Promise<Telemetry>;
  /** Private course PDFs: files in the Origin Private File System, never sent anywhere. */
  privatePdfs: PrivatePdfStore;
  /** Runs one telemetry sync and tallies the per-event verdicts. */
  syncTelemetry(): Promise<SyncReport>;
  /** Fires after the Pending queue changes so the navigation badge refreshes. */
  onPendingChanged(listener: () => void): () => void;
  notifyPendingChanged(): void;
}

export interface ServicesOptions {
  env?: string;
  client?: ApiClient;
  appVersion?: string;
  /** Test hook: how the environment database is opened. */
  openDb?: (env: string) => Promise<OfflineDb>;
  /** Test hook: the private PDF store (an in-memory file system in Vitest). */
  privatePdfs?: PrivatePdfStore;
}

function defaultEnv(): string {
  const configured = import.meta.env?.VITE_QUIPU_ENV;
  return typeof configured === "string" && configured ? configured : "demo";
}

/** Builds the service bundle. The database is opened lazily, once. */
export function createServices(options: ServicesOptions = {}): Services {
  const env = options.env ?? defaultEnv();
  const client = options.client ?? createApiClient();
  const open = options.openDb ?? openOfflineDb;
  const listeners = new Set<() => void>();
  let dbPromise: Promise<OfflineDb> | null = null;
  let telemetryPromise: Promise<Telemetry> | null = null;
  let tally: EventStatus[] = [];

  const getDb = () => (dbPromise ??= open(env));
  const getTelemetry = () =>
    (telemetryPromise ??= getDb().then((db) =>
      createTelemetry(db, {
        client: {
          async telemetrySync(input) {
            const response = await client.telemetrySync(input);
            tally.push(...response.results.map((r) => r.status));
            return response;
          },
        },
      }),
    ));

  return {
    env,
    appVersion: options.appVersion ?? APP_VERSION,
    client,
    getDb,
    getTelemetry,
    privatePdfs: options.privatePdfs ?? createPrivatePdfStore(env),
    async syncTelemetry() {
      const telemetry = await getTelemetry();
      tally = [];
      const summary = await telemetry.sync();
      const count = (s: EventStatus) => tally.filter((t) => t === s).length;
      return {
        sent: summary.sent,
        accepted: count("accepted"),
        alreadyReceived: count("already_received"),
        rejected: count("rejected_permanent"),
        quarantined: count("quarantined"),
        ...(summary.skipped ? { skipped: summary.skipped } : {}),
      };
    },
    onPendingChanged(listener) {
      listeners.add(listener);
      return () => listeners.delete(listener);
    },
    notifyPendingChanged() {
      for (const l of [...listeners]) l();
    },
  };
}

let fallback: Services | null = null;

const ServicesContext = createContext<Services | null>(null);

export function ServicesProvider({ value, children }: { value: Services; children: ReactNode }) {
  return <ServicesContext.Provider value={value}>{children}</ServicesContext.Provider>;
}

/** The provided services, or one shared default bundle when no provider is mounted. */
export function useServices(): Services {
  return useContext(ServicesContext) ?? (fallback ??= createServices());
}
