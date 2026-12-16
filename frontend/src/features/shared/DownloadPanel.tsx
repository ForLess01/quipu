import { CheckCircle2, Download } from "lucide-react";

import { Button, LinkButton } from "../../components/Button";
import { StateNotice } from "../../components/StateNotice";
import { StatusBadge } from "../../components/StatusBadge";
import type { DownloadState } from "./usePackDownload";

interface Props {
  state: DownloadState;
  online: boolean;
  disabled?: boolean;
  onDownload: () => void;
}

/** Download Offline Pack -> progress -> Ready Offline + Open Reader (only after verification). */
export function DownloadPanel({ state, online, disabled, onDownload }: Props) {
  if (state.status === "ready") {
    const first = state.pack.doc_ids[0];
    return (
      <div className="flex flex-col gap-2">
        <StatusBadge tone="ready" icon={CheckCircle2}>
          Ready Offline
        </StatusBadge>
        {first && (
          <LinkButton variant="primary" to={`/reader/${encodeURIComponent(state.pack.pack_id)}/${encodeURIComponent(first)}`}>
            Open Reader
          </LinkButton>
        )}
      </div>
    );
  }
  return (
    <div className="flex flex-col gap-2">
      {state.status === "downloading" && (
        <div role="progressbar" aria-label="Downloading and verifying" aria-busy="true" className="flex flex-col gap-1">
          <div className="h-2 overflow-hidden rounded-badge bg-subtle">
            <div className="h-full w-1/3 animate-pulse rounded-badge bg-brand" />
          </div>
          <span className="text-sm text-muted">Downloading and verifying every file…</span>
        </div>
      )}
      {state.status === "error" && <StateNotice kind="error" title="Download failed">{state.message}</StateNotice>}
      <Button variant="primary" onClick={onDownload} disabled={!online || disabled || state.status === "downloading"}>
        <Download aria-hidden="true" size={20} />
        Download Offline Pack
      </Button>
      {!online && <span className="text-sm text-muted">Requires Internet</span>}
    </div>
  );
}
