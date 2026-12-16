import { FilePlus2, HardDriveDownload, Upload } from "lucide-react";
import { useState } from "react";

import { assertPdf } from "../../api";
import { useServices } from "../../app/services";
import { useOnlineStatus } from "../../app/useOnlineStatus";
import { Button } from "../../components/Button";
import { Card } from "../../components/Card";
import { StateNotice } from "../../components/StateNotice";
import { StatusBadge } from "../../components/StatusBadge";
import type { IngestPdfResponse } from "../../api";
import { describePdfError } from "../shared/errors";
import { formatBytes } from "../shared/format";

/**
 * Add Course PDF (S10, docs/13:97,134,140). It is its own flow, never attached to a search.
 * The two actions are independent: a private copy stays on this device; the editorial upload
 * needs the Internet and an editor key that only lives in this component's memory.
 */
function PdfFlow() {
  const services = useServices();
  const { isOnline } = useOnlineStatus();
  const [file, setFile] = useState<File | null>(null);
  const [fileError, setFileError] = useState<string | null>(null);
  const [saveBusy, setSaveBusy] = useState(false);
  const [saved, setSaved] = useState(false);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [editorKey, setEditorKey] = useState("");
  const [uploadBusy, setUploadBusy] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [uploaded, setUploaded] = useState<IngestPdfResponse | null>(null);
  const supported = services.privatePdfs.supported;

  async function choose(next: File | undefined) {
    setSaved(false);
    setSaveError(null);
    setUploadError(null);
    setUploaded(null);
    setFileError(null);
    setFile(null);
    if (!next) return;
    try {
      await assertPdf(next);
      setFile(next);
    } catch (e) {
      setFileError(describePdfError(e));
    }
  }

  async function saveOnDevice() {
    if (!file) return;
    setSaveBusy(true);
    setSaveError(null);
    setSaved(false);
    try {
      await services.privatePdfs.save(file, file.name);
      setSaved(true);
    } catch (e) {
      setSaveError(describePdfError(e));
    } finally {
      setSaveBusy(false);
    }
  }

  async function confirmUpload() {
    if (!file || !editorKey || !isOnline) return;
    setUploadBusy(true);
    setUploadError(null);
    setUploaded(null);
    const key = editorKey;
    try {
      setUploaded(await services.client.ingestPdf(key, file, file.name));
    } catch (e) {
      setUploadError(describePdfError(e));
    } finally {
      // The key is used once: it never outlives the request.
      setEditorKey("");
      setUploadBusy(false);
    }
  }

  const input = "min-h-12 w-full min-w-0 rounded-card border border-subtle bg-card px-3 text-base";

  return (
    <Card>
      <label className="flex flex-col gap-1 text-sm font-medium">
        Choose PDF
        <input
          type="file"
          accept="application/pdf"
          className={`${input} py-2 file:mr-3 file:rounded-card file:border-0 file:bg-brand/10 file:px-3 file:py-1 file:font-medium`}
          onChange={(e) => {
            void choose(e.target.files?.[0]);
            e.target.value = "";
          }}
        />
      </label>
      <span className="text-sm text-muted">PDF files up to 10 MB.</span>
      {fileError && (
        <StateNotice kind="error" title="This file cannot be used">
          {fileError}
        </StateNotice>
      )}
      {file && (
        <div className="flex min-w-0 flex-col">
          <span className="break-words font-medium">{file.name}</span>
          <span className="tabular text-sm text-muted">{formatBytes(file.size)}</span>
        </div>
      )}

      <section aria-labelledby="pdf-private-heading" className="flex flex-col gap-2">
        <h3 id="pdf-private-heading" className="font-semibold">
          Keep it private
        </h3>
        <p className="text-sm text-muted">A private copy is never uploaded. You can open it from Library, even offline.</p>
        <Button onClick={() => void saveOnDevice()} disabled={!file || saveBusy || !supported}>
          <HardDriveDownload aria-hidden="true" size={20} />
          Save on This Device
        </Button>
        {!supported && (
          <span className="text-sm text-muted">This browser does not support saving private PDFs.</span>
        )}
        {saveBusy && <StateNotice kind="loading" title="Saving…" />}
        {saved && (
          <StatusBadge tone="ready">Saved. This PDF stays on this device only.</StatusBadge>
        )}
        {saveError && (
          <StateNotice kind="error" title="Could not save this PDF">
            {saveError}
          </StateNotice>
        )}
      </section>

      <section aria-labelledby="pdf-upload-heading" className="flex flex-col gap-2">
        <h3 id="pdf-upload-heading" className="font-semibold">
          Share with the library
        </h3>
        <p className="text-sm text-muted">For editors only. The file is sent once, when you confirm. Nothing is sent automatically.</p>
        <label className="flex flex-col gap-1 text-sm font-medium">
          Editor key
          <input
            type="password"
            autoComplete="off"
            className={input}
            value={editorKey}
            onChange={(e) => setEditorKey(e.target.value)}
          />
        </label>
        <Button variant="primary" onClick={() => void confirmUpload()} disabled={!file || !editorKey || !isOnline || uploadBusy}>
          <Upload aria-hidden="true" size={20} />
          Confirm Upload
        </Button>
        {!isOnline && (
          <span data-testid="pdf-offline" className="text-sm text-muted">
            Requires Internet
          </span>
        )}
        {uploadBusy && <StateNotice kind="loading" title="Uploading…" />}
        {uploadError && (
          <StateNotice kind="error" title="Upload failed">
            {uploadError}
          </StateNotice>
        )}
        {uploaded && (
          <div className="flex min-w-0 flex-col gap-1" role="status">
            <StatusBadge tone="ready">Uploaded</StatusBadge>
            <span className="break-words font-medium">{uploaded.title}</span>
            <span className="tabular text-sm text-muted">
              {uploaded.word_count.toLocaleString("en-US")} words · {formatBytes(uploaded.bytes)}
            </span>
          </div>
        )}
      </section>
    </Card>
  );
}

export function AddCoursePdf() {
  const [open, setOpen] = useState(false);
  return (
    <section className="flex flex-col gap-3" aria-labelledby="pdf-heading">
      <h2 id="pdf-heading" className="text-lg font-semibold">
        Course PDFs
      </h2>
      <p className="text-sm text-muted">Add a PDF from your course. It is separate from search.</p>
      <div>
        <Button onClick={() => setOpen((v) => !v)} aria-expanded={open}>
          <FilePlus2 aria-hidden="true" size={20} />
          Add Course PDF
        </Button>
      </div>
      {open && <PdfFlow />}
    </section>
  );
}
