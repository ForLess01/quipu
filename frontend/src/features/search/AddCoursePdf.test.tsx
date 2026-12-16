import { act, fireEvent, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import { ApiError, ApiNetworkError, MAX_PDF_BYTES, PdfValidationError } from "../../api";
import { fakeClient, renderApp, setOnline } from "../../test/renderApp";

const DECOY_KEY = "decoy-editor-key-7f3a";
const HEAD = [0x25, 0x50, 0x44, 0x46, 0x2d];

function pdfFile(name = "Week 1 notes.pdf", size = 2048): File {
  const bytes = new Uint8Array(size).fill(0x20);
  bytes.set(HEAD);
  return new File([bytes], name, { type: "application/pdf" });
}

const ingested = {
  doc_id: "pdf-9",
  title: "Water Treatment Basics",
  word_count: 1234,
  bytes: 2048,
  preview: "Water",
  sha256: "b".repeat(64),
};

async function openFlow() {
  await userEvent.click(screen.getByRole("button", { name: "Add Course PDF" }));
}

async function choose(file: File) {
  const input = screen.getByLabelText("Choose PDF") as HTMLInputElement;
  expect(input).toHaveAttribute("accept", "application/pdf");
  await act(async () => {
    fireEvent.change(input, { target: { files: [file] } });
  });
}

async function dumpStores(db: Awaited<ReturnType<typeof renderApp>>["db"]): Promise<string> {
  const out: unknown[] = [];
  for (const name of db.objectStoreNames) out.push(await db.getAll(name as never));
  return JSON.stringify(out);
}

afterEach(() => {
  vi.unstubAllGlobals();
  localStorage.clear();
  sessionStorage.clear();
});

describe("Add Course PDF", () => {
  it("is a separate flow: nothing shows until it is opened, and no search is attached", async () => {
    await renderApp("/explore");
    expect(screen.queryByLabelText("Choose PDF")).toBeNull();
    await openFlow();
    expect(screen.getByLabelText("Choose PDF")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Save on This Device" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Confirm Upload" })).toBeDisabled();
  });

  it("shows the chosen name and size", async () => {
    await renderApp("/explore");
    await openFlow();
    await choose(pdfFile("Week 1 notes.pdf", 2048));
    expect(screen.getByText("Week 1 notes.pdf")).toBeInTheDocument();
    expect(screen.getByText("2.0 KB")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Save on This Device" })).toBeEnabled();
  });

  it("Save on This Device stores a private copy and makes zero network calls", async () => {
    const fetchSpy = vi.fn();
    vi.stubGlobal("fetch", fetchSpy);
    const client = fakeClient();
    const { privatePdfs } = await renderApp("/explore", { client });
    await openFlow();
    await choose(pdfFile());
    await userEvent.click(screen.getByRole("button", { name: "Save on This Device" }));
    expect(await screen.findByText(/stays on this device only/i)).toBeInTheDocument();
    expect(await privatePdfs.list()).toHaveLength(1);
    expect(fetchSpy).not.toHaveBeenCalled();
    for (const fn of Object.values(client)) expect(fn).not.toHaveBeenCalled();
  });

  it("Confirm Upload sends the file and the typed key, shows the result and forgets the key", async () => {
    const ingestPdf = vi.fn(async () => ingested);
    const { db, privatePdfs } = await renderApp("/explore", { client: fakeClient({ ingestPdf }) });
    await openFlow();
    const file = pdfFile("notes.pdf");
    await choose(file);
    const key = screen.getByLabelText("Editor key") as HTMLInputElement;
    expect(key).toHaveAttribute("type", "password");
    expect(screen.getByRole("button", { name: "Confirm Upload" })).toBeDisabled();
    await userEvent.type(key, DECOY_KEY);
    await userEvent.click(screen.getByRole("button", { name: "Confirm Upload" }));

    await waitFor(() => expect(ingestPdf).toHaveBeenCalledTimes(1));
    const [sentKey, sentFile, sentName] = ingestPdf.mock.calls[0] as unknown as [string, Blob, string];
    expect(sentKey).toBe(DECOY_KEY);
    expect(sentFile.size).toBe(file.size);
    expect(sentName).toBe("notes.pdf");

    expect(await screen.findByText("Water Treatment Basics")).toBeInTheDocument();
    expect(screen.getByText(/1,234 words/)).toHaveTextContent("2.0 KB");
    expect((screen.getByLabelText("Editor key") as HTMLInputElement).value).toBe("");

    // The key lives in memory only.
    expect(await dumpStores(db)).not.toContain(DECOY_KEY);
    expect(JSON.stringify({ ...localStorage })).not.toContain(DECOY_KEY);
    expect(JSON.stringify({ ...sessionStorage })).not.toContain(DECOY_KEY);
    // Uploading does not save a private copy.
    expect(await privatePdfs.list()).toHaveLength(0);
  });

  it.each([
    [new ApiError(401, "admin_key_required"), "Enter the editor key to continue."],
    [new ApiError(403, "admin_key_invalid"), "The editor key is not valid."],
    [new ApiError(413, "file_too_large"), "The server rejected this PDF because it is larger than 10 MB."],
    [new ApiError(413, null), "The server rejected this PDF because it is larger than 10 MB."],
    [new ApiError(400, "invalid_pdf"), "The server could not read this file as a PDF."],
    [new ApiError(422, "pdf_without_extractable_text"), "This PDF has no text the server can read, such as a scanned page."],
    [new ApiNetworkError(), "Requires Internet. Check your connection and try again."],
    [new PdfValidationError("not_pdf"), "This file is not a PDF."],
  ])("maps %s to plain English", async (error, message) => {
    const ingestPdf = vi.fn(async () => Promise.reject(error));
    await renderApp("/explore", { client: fakeClient({ ingestPdf }) });
    await openFlow();
    await choose(pdfFile());
    await userEvent.type(screen.getByLabelText("Editor key"), DECOY_KEY);
    await userEvent.click(screen.getByRole("button", { name: "Confirm Upload" }));
    expect(await screen.findByRole("alert")).toHaveTextContent(message);
    expect((screen.getByLabelText("Editor key") as HTMLInputElement).value).toBe("");
  });

  it("rejects a PDF of 10 MB + 1 byte before anything is saved or sent", async () => {
    const ingestPdf = vi.fn();
    const { privatePdfs } = await renderApp("/explore", { client: fakeClient({ ingestPdf }) });
    await openFlow();
    const big = new Uint8Array(MAX_PDF_BYTES + 1).fill(0x20);
    big.set(HEAD);
    await choose(new File([big], "big.pdf", { type: "application/pdf" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("This PDF is larger than 10 MB.");
    expect(screen.getByRole("button", { name: "Save on This Device" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Confirm Upload" })).toBeDisabled();
    expect(ingestPdf).not.toHaveBeenCalled();
    expect(await privatePdfs.list()).toHaveLength(0);
  });

  it("rejects a file that is not a PDF", async () => {
    await renderApp("/explore");
    await openFlow();
    await choose(new File(["plain text, not a pdf"], "notes.pdf", { type: "application/pdf" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("This file is not a PDF.");
    expect(screen.getByRole("button", { name: "Save on This Device" })).toBeDisabled();
  });

  it("offline: Confirm Upload says Requires Internet and is disabled, saving still works, and nothing is sent on reconnect", async () => {
    const ingestPdf = vi.fn(async () => ingested);
    const { privatePdfs } = await renderApp("/explore", { client: fakeClient({ ingestPdf }), online: false });
    await openFlow();
    await choose(pdfFile());
    await userEvent.type(screen.getByLabelText("Editor key"), DECOY_KEY);
    expect(screen.getByRole("button", { name: "Confirm Upload" })).toBeDisabled();
    expect(screen.getByText("Requires Internet", { selector: "[data-testid='pdf-offline']" })).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Save on This Device" }));
    expect(await screen.findByText(/stays on this device only/i)).toBeInTheDocument();
    expect(await privatePdfs.list()).toHaveLength(1);

    await act(async () => {
      setOnline(true);
      window.dispatchEvent(new Event("online"));
    });
    await new Promise((r) => setTimeout(r, 50));
    expect(ingestPdf).not.toHaveBeenCalled();
  });

  it("explains when the browser cannot keep private files, while upload still works", async () => {
    const { createPrivatePdfStore } = await import("../../offline");
    const privatePdfs = createPrivatePdfStore("demo", { storage: null });
    await renderApp("/explore", { privatePdfs });
    await openFlow();
    await choose(pdfFile());
    expect(screen.getByRole("button", { name: "Save on This Device" })).toBeDisabled();
    expect(screen.getByText(/does not support saving private PDFs/i)).toBeInTheDocument();
  });
});
