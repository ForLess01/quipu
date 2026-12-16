import {
  ApiError,
  ApiNetworkError,
  ClientValidationError,
  PdfValidationError,
} from "../../api";
import { IntegrityError, PackCapExceededError, PrivatePdfUnsupportedError, QuotaExceededError } from "../../offline";

const API_MESSAGES: Record<string, string> = {
  no_active_release: "No model release is active yet. Ask your IT administrator to activate one.",
  no_data_available: "No readings are available for this topic right now. Try again later.",
  essentials_exceed_budget: "Your pinned readings do not fit the storage budget. Unpin one and try again.",
  pack_exceeds_budget: "This pack is larger than its storage budget. Exclude a reading and try again.",
  doc_ids_not_eligible: "One of these readings is not available right now. Search its topic again.",
  decision_not_found: "This plan expired. Open the topic again to plan a new pack.",
  route_not_in_catalog: "Choose two different articles from the Peru catalog.",
  environment_mismatch: "This app version does not match the server environment.",
  admin_key_required: "Enter the admin key to continue.",
  admin_key_invalid: "The admin key is not valid.",
  simulated_batch_only_in_demo: "Chaos tests only run in the Demo environment.",
  active_release_conflict: "The active release changed. Reload the console and try again.",
  release_not_eligible: "That release cannot be activated.",
  validation_error: "The request was not accepted. Reload and try again.",
};

/** Plain-English message for any failure the screens can meet. */
export function describeError(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.status === 401) return API_MESSAGES.admin_key_required;
    if (error.status === 403 && error.code === "admin_key_invalid") return API_MESSAGES.admin_key_invalid;
    if (error.code && API_MESSAGES[error.code]) return API_MESSAGES[error.code];
    if (error.status >= 500) return "The server is not available right now. Try again in a moment.";
    return "Something went wrong. Try again.";
  }
  if (error instanceof ApiNetworkError) return "Requires Internet. Check your connection and try again.";
  if (error instanceof QuotaExceededError) {
    return "Not enough free storage on this device for this pack. Free some space and try again.";
  }
  if (error instanceof PackCapExceededError) return "This pack is larger than the 25 MB limit. Exclude a reading.";
  if (error instanceof IntegrityError) {
    return "Integrity Mismatch: the download did not match its checksums, so nothing was saved.";
  }
  if (error instanceof ClientValidationError) return "That choice is not valid. Pick one from the list.";
  if (error instanceof Error && error.message === "This pack is already saved") {
    return "This pack is already saved. Open it from Library.";
  }
  return "Something went wrong. Try again.";
}

/** True when the error means the admin key was rejected. */
export function isAdminKeyError(error: unknown): boolean {
  return error instanceof ApiError && (error.status === 401 || error.status === 403) && error.code !== "simulated_batch_only_in_demo";
}

/** Plain-English message for the Add Course PDF flow (save on device and editorial upload). */
export function describePdfError(error: unknown): string {
  if (error instanceof PdfValidationError) {
    if (error.reason === "too_large") return "This PDF is larger than 10 MB.";
    if (error.reason === "empty") return "This file is empty.";
    return "This file is not a PDF.";
  }
  if (error instanceof PrivatePdfUnsupportedError) return "This browser does not support saving private PDFs.";
  if (error instanceof QuotaExceededError) {
    return "Not enough free storage on this device for this PDF. Free some space and try again.";
  }
  if (error instanceof ApiError) {
    if (error.status === 401) return "Enter the editor key to continue.";
    if (error.status === 403) return "The editor key is not valid.";
    if (error.status === 413 || error.code === "file_too_large") {
      return "The server rejected this PDF because it is larger than 10 MB.";
    }
    if (error.code === "invalid_pdf") return "The server could not read this file as a PDF.";
    if (error.code === "pdf_without_extractable_text") {
      return "This PDF has no text the server can read, such as a scanned page.";
    }
  }
  return describeError(error);
}
