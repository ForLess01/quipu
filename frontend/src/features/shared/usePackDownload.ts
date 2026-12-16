import { useState } from "react";

import type { PackPlanResponse, RouteSuggestResponse } from "../../api";
import type { PackRecord } from "../../offline";
import { useServices, type Services } from "../../app/services";
import { describeError } from "./errors";
import { downloadPlanned, rememberRoute, routeGrant } from "./pipeline";

export type DownloadState =
  | { status: "idle" }
  | { status: "downloading" }
  | { status: "ready"; pack: PackRecord }
  | { status: "error"; message: string };

/** Opt-in telemetry: one `pack_verified` event per verified pack; a no-op while telemetry is OFF. */
async function recordPackVerified(services: Services, decisionId: string, docId: string | undefined) {
  if (!docId) return;
  try {
    const telemetry = await services.getTelemetry();
    await telemetry.record({
      decision_id: decisionId,
      doc_id: docId,
      event_type: "pack_verified",
      interaction_origin: "suggested_list",
      outcome: "opened_local",
    });
  } catch {
    // Telemetry never blocks or fails a download.
  }
}

/** Download button state machine; `ready` is set only after the verified atomic commit. */
export function usePackDownload() {
  const services = useServices();
  const [state, setState] = useState<DownloadState>({ status: "idle" });

  async function start(plan: PackPlanResponse, title: string, route?: RouteSuggestResponse) {
    setState({ status: "downloading" });
    try {
      const db = await services.getDb();
      const { pack } = await downloadPlanned(db, services.client, plan, title, !!route);
      if (route) rememberRoute(db, pack.pack_id, routeGrant(route));
      services.notifyPendingChanged();
      setState({ status: "ready", pack });
      void recordPackVerified(services, plan.decision_id, pack.doc_ids[0]);
    } catch (error) {
      setState({ status: "error", message: describeError(error) });
    }
  }

  return { state, start, reset: () => setState({ status: "idle" }) };
}
