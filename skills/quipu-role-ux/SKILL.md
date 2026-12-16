---
name: quipu-role-ux
description: "Trigger: Quipu UI, role-based UX, student view, AI inspector, admin console, offline screen, PWA layout. Enforce Quipu's role-separated, progressive-disclosure, mobile-first English UX."
license: Apache-2.0
metadata:
  author: "ForLess01"
  version: "1.0"
---

## Activation Contract

Load this skill before designing, building, or reviewing any Quipu frontend screen, route, navigation bar, drawer, chart placement, or empty/offline state.

## Hard Rules

- Render 100% of UI chrome, buttons, labels, badges, and errors in natural English (rubric requirement); show `ES` / `EN` tags on multilingual academic content.
- Keep the Student default flow free of ML jargon (no raw PCA, NMF, Silhouette, or MDP terminology blocking search or download).
- Reach offline reading in at most 3 student taps: `Search` -> `Review human-readable pack` -> `Download Offline Pack` -> `Read`.
- Gate all ML/RL charts (`PCA 2D`, `NMF`, `Ward Tree`, `Q-Learning vs Greedy`) behind an opt-in `AI Inspector` toggle/drawer so evaluators inspect science on demand without cluttering students.
- Isolate IT MLOps controls strictly under `/admin` protected by `X-Admin-Key`; never place admin controls in the Student bottom tab bar.
- Enforce mobile-first ergonomics: `100dvh`, `env(safe-area-inset-bottom)`, `>= 48x48px` touch targets, `>= 8px` spacing, hover effects inside `@media (hover: hover) and (pointer: fine)`, and text + icon on every status (never color-only).
- Cover all 6 states on every screen: `Empty`, `Loading`, `Loaded`, `Error/Partial`, `Offline`, and `Long Content`.
- Never report `Ready Offline` before all pack files pass local SHA-256 verification in IndexedDB.

## Decision Gates

| Active User Role | Primary Goal | Visible Navigation & Content | Hidden / Deferred |
|---|---|---|---|
| **Student (Default)** | Study offline fast | Bottom nav (`Explore`, `Library`, `Pending`, `Settings`), human pack summary (subtopics, min, KB), Reader + local notes | Raw ML charts, `/admin` controls |
| **Evaluator (`AI Inspector` ON)** | Audit ML & RL quality | Expandable `AI Inspector` sheet (`PCA 2D`, `NMF`, `Ward Tree`, `RL vs Greedy`) + `Guided Route` mode | `/admin` mutations |
| **Academic Editor** | Add course materials | `Add Course PDF` (<=10 MB) in `Explore` + Git PR workflow (`data/curated/`) | Separate CMS dashboard |
| **IT / MLOps Admin (`/admin`)** | Govern models & CI/CT | Environment header (`Demo`/`Pilot`/`Prod`) + 4 tabs (`Telemetry & Quarantine`, `Champion vs Challenger`, `Model Registry & Rollback`, `Pipelines & Chaos`) | Student private notes & raw search text |

## Execution Steps

1. Identify which user role owns the target screen from the Decision Gates table.
2. Check mobile (`375px`) layout first, then adapt to desktop (`1280px`) without horizontal overflow.
3. Apply Quipu #10 design tokens (`#0B1220`, `#0F4C81`, `#14B8A6`, `#F59E0B`) and editorial reading typography (`max-w-prose`).
4. Verify offline behavior: degrade search to IndexedDB local search, disable network-only buttons with clear text reasons, and preserve `Pending` queueing.
5. Run the 6-state UX checklist before marking the screen complete.

## Output Contract

For every UI change, report:
- Target role(s) affected and progressive-disclosure boundary preserved.
- All 6 UX states implemented and mobile (`375px`) + desktop (`1280px`) verification status.
- Any English copy or offline-state gaps resolved.

## References

- `references/role-views.md` — local pointer to Quipu's UI/UX architecture and PRD specifications.
