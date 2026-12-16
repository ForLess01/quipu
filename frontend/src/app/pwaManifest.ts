import type { ManifestOptions } from "vite-plugin-pwa";

/** Brand sapphire (docs/13 primitive `--q-sapphire-700`); kept in sync with tokens.css by a test. */
export const THEME_COLOR = "#0F4C81";
/** Light canvas (docs/13 semantic `--surface-canvas`, light mode). */
export const BACKGROUND_COLOR = "#F8FAFC";

export const pwaManifest: Partial<ManifestOptions> = {
  name: "Quipu",
  short_name: "Quipu",
  description: "Predictive offline knowledge engine for study packs.",
  lang: "en",
  start_url: "/",
  scope: "/",
  display: "standalone",
  orientation: "portrait-primary",
  theme_color: THEME_COLOR,
  background_color: BACKGROUND_COLOR,
  icons: [
    { src: "/icon-192.png", sizes: "192x192", type: "image/png" },
    { src: "/icon-512.png", sizes: "512x512", type: "image/png" },
  ],
};
