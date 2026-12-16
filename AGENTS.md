# Quipu — Project Agent Instructions (`AGENTS.md`)

## 1. Session Start & Multi-Agent Continuity (MANDATORY)
1. **Read `HANDOFF.md` and `QUIPU_MASTER_GUIDE.md` FIRST** before touching any file or running any build. `HANDOFF.md` holds the live state/next task; `QUIPU_MASTER_GUIDE.md` is the master index routing every topic to its exact document and update protocol.
2. **Consult the target document routed by `QUIPU_MASTER_GUIDE.md`** before changing architecture, UI/UX, API contracts, DB schemas, or ML pipelines.
3. **Update `HANDOFF.md` at the end of EVERY completed work unit** (completed checkboxes, files changed, tests verified, exact next step, and any open blocker).

## 2. Project Identity
- **Product:** `Quipu` (*Predictive Offline Knowledge Engine*, SIS320 Unit 2, UNA Puno).
- **Repository:** `https://github.com/ForLess01/quipu` (branch `main`, public for unmetered GitHub Actions & `ghcr.io`).
- **UI Language:** 100% English for all deployed user-facing UI strings; bilingual (`EN` + `ES`) academic search and content supported.

## 3. Local & Installed Skills
| Skill | Trigger | Path |
|---|---|---|
| `quipu-role-ux` | Quipu UI, role-based UX, student view, AI inspector, admin console, offline screen, PWA layout | `skills/quipu-role-ux/SKILL.md` |
| `fastapi` | FastAPI routes, Pydantic models, async dependencies | `~/.agents/skills/fastapi/SKILL.md` |
| `supabase-postgres-best-practices` | PostgreSQL DDL, indexing, connection pooling | `~/.agents/skills/supabase-postgres-best-practices/SKILL.md` |
| `multi-stage-dockerfile` | Lightweight `linux/amd64` Docker images | `~/.agents/skills/multi-stage-dockerfile/SKILL.md` |
| `playwright-best-practices` | Offline E2E tests (`context.setOffline(true)`) | `~/.agents/skills/playwright-best-practices/SKILL.md` |
| `pwa-development` | Service Worker, IndexedDB, storage quotas, Workbox | `~/.agents/skills/pwa-development/SKILL.md` |
| `ui-ux-pro-max` / `mobile-native` | Responsive mobile ergonomics, UX polish, charts | `~/.agents/skills/ui-ux-pro-max/SKILL.md` |
| `github-actions` + `branch-pr` + `work-unit-commits` | GitHub Actions CI/CD/CT/Monitoring YAML, PRs, atomic commits | `~/.agents/skills/github-actions/SKILL.md` |

## 4. Non-Negotiable Engineering & Safety Rules
1. **Toolchain Lock (STRICT):**
   - **Frontend (JS/TS):** **ALWAYS use `pnpm`** (`pnpm install`, `pnpm add`, `pnpm dev`, `pnpm build`, `pnpm exec`, `pnpm-lock.yaml`). **NEVER use `npm`, `yarn`, or commit `package-lock.json` / `yarn.lock`.**
   - **Backend (Python):** **ALWAYS use `uv`** (`uv sync`, `uv add`, `uv run pytest`, `uv run ruff`, `uv.lock`). **NEVER use bare `pip` or system `python` outside `uv`.**
2. **Notify User Before Editing Normative Docs:** Follow [the master guide](QUIPU_MASTER_GUIDE.md#1-regla-de-oro-sobre-edición-de-documentos-obligatoria) for governance documents, specifications, `docs/01_*`–`docs/17_*`, `docs/datasets/*`, `docs/articulos/*` and `skills/*`. First inform the user of the exact file, proposed change and technical reason, and wait for approval. Update operational logs `HANDOFF.md` and `docs/04_BITACORA_INVESTIGACION.md` per work unit and report them to the user.
3. **Verify Before Modifying:** NEVER modify existing code, schemas, or configs until you have read the file, verified dependencies/contracts, and confirmed the impact. Run relevant tests before and after every change.
4. **Never Push Local Agent Artifacts or Secrets:** Local agent workspaces and caches (`.atl/`, `.engram/`, `.sdd/`, `.claude/`, `.codex/`, `.cursor/`, `.gemini/`, `graphify-out/`, `.graphify/`, `try/`, `.env`, `.env.*`) may be kept locally for session tracking, but MUST remain in `.gitignore` and MUST NEVER be staged, committed, or pushed to `origin`.
5. **Explicit Confirmation for Git History & Destructive Ops:** Ask explicit user confirmation before `git commit`, `git push`, `git reset --hard`, `rm -rf`, or modifying `.env`/secrets. Never add `Co-Authored-By` or AI attribution to commits; use conventional commits only.
6. **Ethical Data & API Rate-Limit Discipline:** Never bypass anti-bot challenges (e.g., DSpace Anubis or SciELO 403). Enforce per-connector rate limits (`arXiv 1 req/3s Lock`, `CrossRef 3 req/s + mailto`, `DOAJ <= 1.5 req/s`, `ALICIA/LA Ref <= 1 req/s`, Wikimedia descriptive `User-Agent` + title batching) + 30-min TTL cache + Snapshot Fallback.
7. **Privacy by Design:** Keep telemetry opt-in (`OFF` by default) and NEVER transmit student notes, raw free-text queries, GPS, or IP in application payloads. Free-text search stays on device. Federated search uses only explicitly selected catalog `topic_id` values; never encode user text in IDs, logs, analytics or cache keys. Use session-relative `elapsed_ms` for offline events, not server receipt times.
8. **ML Quality & Promotion Gates:** Never weaken evaluation thresholds or bypass the Champion–Challenger statistical gate (`BEIR/SciFact NDCG@5 >= 0.55`, `Isolation Forest ROC-AUC >= 0.98`, `Q-Learning topic coverage >= Greedy`, `Paired Bootstrap CI_lo > 0`, `McNemar p < 0.05`, worst quartile `>= -2 pp`, `100%` offline SHA-256 integrity).
