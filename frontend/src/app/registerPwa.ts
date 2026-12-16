import { registerSW } from "virtual:pwa-register";

/** Registers the Workbox service worker (autoUpdate). Browser entry only. */
export function registerPwa() {
  registerSW({ immediate: true });
}
