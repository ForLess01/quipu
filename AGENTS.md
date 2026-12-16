# Quipu — Project Agent Instructions (`AGENTS.md`)

## Project Identity
- **Product:** `Quipu` (*Predictive Offline Knowledge Engine*, SIS320 Unit 2, UNA Puno).
- **UI Language:** 100% English for all deployed user-facing UI strings; bilingual (`EN` + `ES`) academic search and content supported.
- **Master Hub:** Read `OFFGRID_MASTER_PLAN.md` and `docs/` before modifying architecture or ML contracts.

## Local Project Skills
| Skill | Trigger | Path |
|---|---|---|
| `quipu-role-ux` | Quipu UI, role-based UX, student view, AI inspector, admin console, offline screen, PWA layout | `skills/quipu-role-ux/SKILL.md` |

## Non-Negotiable Engineering Guardrails
- Never bypass anti-bot challenges (e.g., DSpace Anubis or SciELO 403).
- Keep telemetry opt-in (`OFF` by default) and never store student notes or raw free-text queries on the server.
- Enforce per-connector rate limits (`arXiv 1 req/3s`, `CrossRef 3 req/s`, `ALICIA <= 1 req/s`) + 30-min TTL cache + Snapshot Fallback.
- Never auto-promote a candidate model without passing the Champion–Challenger statistical gate and offline integrity checks.
