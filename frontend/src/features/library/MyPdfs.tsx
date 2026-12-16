import { FileText } from "lucide-react";
import { useState } from "react";

import { useServices } from "../../app/services";
import { Button } from "../../components/Button";
import { Card } from "../../components/Card";
import { StateNotice } from "../../components/StateNotice";
import type { PrivatePdf } from "../../offline";
import { describePdfError } from "../shared/errors";
import { formatBytes } from "../shared/format";
import { useAsyncData } from "../shared/useAsyncData";

/** How long the object URL stays valid after the viewer window is opened. */
export const OBJECT_URL_TTL_MS = 60_000;

function savedLabel(iso: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "Saved";
  return `Saved ${date.toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" })}`;
}

/** Library section for private course PDFs: open, delete, and the six screen states (docs/13:82). */
export function MyPdfs() {
  const services = useServices();
  const { state, reload } = useAsyncData<PrivatePdf[]>(() => services.privatePdfs.list(), [services]);
  const [confirming, setConfirming] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function openPdf(pdf: PrivatePdf) {
    setError(null);
    // Open the window first, inside the tap, so the browser does not treat it as a pop-up.
    const win = window.open("", "_blank");
    if (!win) {
      setError("Your browser blocked the PDF window. Allow pop-ups for this site and try again.");
      return;
    }
    try {
      const url = URL.createObjectURL(await services.privatePdfs.open(pdf.id));
      win.location.href = url;
      setTimeout(() => URL.revokeObjectURL(url), OBJECT_URL_TTL_MS);
    } catch (e) {
      win.close();
      setError(describePdfError(e));
    }
  }

  async function deletePdf(pdf: PrivatePdf) {
    setError(null);
    try {
      await services.privatePdfs.remove(pdf.id);
      setConfirming(null);
      reload();
    } catch (e) {
      setError(describePdfError(e));
    }
  }

  return (
    <section aria-labelledby="my-pdfs-heading" className="flex flex-col gap-3">
      <h2 id="my-pdfs-heading" className="text-lg font-semibold">
        My PDFs
      </h2>
      {!services.privatePdfs.supported && (
        <StateNotice kind="empty" title="Private PDFs are not available in this browser.">
          Course PDFs can only be kept privately on browsers that support it.
        </StateNotice>
      )}
      {services.privatePdfs.supported && state.status === "loading" && (
        <StateNotice kind="loading" title="Loading your PDFs…" />
      )}
      {services.privatePdfs.supported && state.status === "error" && (
        <StateNotice kind="error" title="Could not open your private PDFs">
          {describePdfError(state.error)}
        </StateNotice>
      )}
      {services.privatePdfs.supported && state.status === "ready" && state.data.length === 0 && (
        <StateNotice kind="empty" title="No private PDFs yet.">
          Add a course PDF from Explore and choose Save on This Device.
        </StateNotice>
      )}
      {error && <StateNotice kind="error" title="Something went wrong">{error}</StateNotice>}
      {services.privatePdfs.supported && state.status === "ready" && state.data.length > 0 && (
        <ul className="flex flex-col gap-3">
          {state.data.map((pdf) => (
            <li key={pdf.id}>
              <Card>
                <div className="flex min-w-0 items-start gap-2">
                  <FileText aria-hidden="true" size={20} className="mt-1 shrink-0" />
                  <div className="flex min-w-0 flex-col">
                    <span className="break-words font-medium">{pdf.name}</span>
                    <span className="tabular text-sm text-muted">
                      {formatBytes(pdf.bytes)} · {savedLabel(pdf.savedAt)}
                    </span>
                  </div>
                </div>
                <div className="flex flex-wrap gap-2">
                  <Button aria-label={`Open ${pdf.name}`} onClick={() => void openPdf(pdf)}>
                    Open
                  </Button>
                  {confirming === pdf.id ? (
                    <>
                      <Button variant="danger" aria-label={`Confirm delete ${pdf.name}`} onClick={() => void deletePdf(pdf)}>
                        Confirm delete
                      </Button>
                      <Button aria-label={`Keep ${pdf.name}`} onClick={() => setConfirming(null)}>
                        Keep
                      </Button>
                    </>
                  ) : (
                    <Button variant="danger" aria-label={`Delete ${pdf.name}`} onClick={() => setConfirming(pdf.id)}>
                      Delete
                    </Button>
                  )}
                </div>
              </Card>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
