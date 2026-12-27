# SmallCap Lab - permanent instructions for Claude Code

## Project identity

SmallCap Lab is a Spanish-language, education-first web platform for US-listed small-cap and micro-cap equity research. It supports this validated journey: LEARN -> RESEARCH -> FORMALIZE A HYPOTHESIS -> BACKTEST -> CRITICALLY INTERPRET. E1-E3 do NOT route real orders or connect to funded brokerage accounts. Future phases may address paper trading and, after separate design and risk/compliance review, automated trading.

**Source of truth, in priority order**
1. `docs/PRD.md`: approved product scope, pages E1-E3, acceptance criteria and the 15 QA edge cases.
2. `docs/ARQUITECTURA_Y_CONTRATOS.md`: baseline architecture, data/temporal contracts, technical decisions and boundaries.
3. `docs/PLAN_ENTREGAS_Y_PRUEBAS.md`: increments, gates, test strategy and done criteria.
4. `PROMPT_MAESTRO.md`: execution protocol and precise scope of the requested milestone.
5. `docs/ESTADO_PROYECTO.md`: actual development state, blockers and next step, to be maintained after each increment.

If documents disagree, report the contradiction with a proposed resolution BEFORE implementing the disputed feature. Do not treat sample code or synthetic fixture results as real market evidence.

## What to build and what not to build

- Scope E1: frontend, backend, auth, Academy A01-A04, a sourced external-tools and public trading-methodologies library, 40 glossary terms, four quizzes, progress, contextual AI mentor with citations and offline/fallback mode.
- Scope E2: persistent historical instrument identity, historical OHLCV, source/version catalog, PIT-aware exploration and screening, historical replay, notebook, SEC EDGAR adapter, and data-quality dashboard.
- Scope E3: a typed, versioned strategy DSL; daily-only long-only no-margin simulator; audit-grade trade reconstruction; cost scenarios; in/out-of-sample; reproducible reports.
- Outside scope: real-money routing, broker credentials, auto-executing LLM actions, scalping, shorting, options, premarket execution, signals promising profit, an open strategy marketplace, public redistributable market data without license verification.
- Treat profitability as a hypothesis to test, never as a promised outcome or success requirement.

## Non-negotiable principles

1. **Truthful data**: synthetic data must be labeled `SINTETICO/DEMO` on every page, graph, download and report. NEVER invent market prices, financial reports, backtest returns, strategy rankings, data licenses or provider capabilities.
2. **Point-in-time consistency**: keep `event_at`, `published_at`, `available_at`, `ingested_at`, and source versions when applicable. Queries at time t can access only inputs known at or before t. Present-day market cap and free float are NOT valid replacements for missing historical observations.
3. **No survivorship bias claims without proof**: require historical instrument universe including delisted securities to claim bias-controlled backtests. Missing universe or PIT coverage leads to a critical warning and exploratory-only output or a blocked run.
4. **Execution realism**: for EOD daily bars, a signal from close of session t can first fill at open of next eligible session t+1, with auditable costs, missing-bar behavior, cash and liquidity constraints. Never rely on same-bar fills that depend on unavailable information; no fictional execution of intraday stops from daily OHLC alone.
5. **Reproducibility**: strategy version, data snapshot/manifest hash, engine code version, parameter set, costs, calendar and random seed (if applicable) must be persisted. Same inputs must yield identical results on deterministic fixtures.
6. **Account security**: authorization server-side; user-scoped reads/exports; secrets in environment variables or secret manager, never in browser bundle, Git, prompts, analytics or logs. Never expose one user's notes to another user or the AI mentor.
7. **LLM is not a broker**: AI may explain, propose drafts and help troubleshoot; it must not execute arbitrary generated Python, connect to a brokerage, or place orders. Human review is required to save a generated typed strategy specification.
8. **Honest UX**: accessible, mobile-responsive, premium dark-first UI in Spanish. Show real state: loading, empty, error, source unavailable, partial coverage, demo. Do not place nonworking links or pretend future modules exist.
9. **Risk-first learning**: include failure cases, fraud and dilution risks, liquidity, volatility, slippage and overfitting.
10. **No unapproved spend**: do not register for paid APIs, purchase services, start deployed resources or commit cost without explicit user approval. Local mock/fixture development is allowed only when clearly labeled.

## Recommended architecture (validate, then implement)

Monorepo layout:
```
apps/web/                 Next.js App Router, TypeScript, Tailwind, accessible components
services/api/             Python FastAPI, Pydantic v2, SQLAlchemy, Alembic
packages/contracts/       Generated TS client/types from OpenAPI; avoid divergent schemas
infra/                    Local docker-compose for PostgreSQL, deployment stubs later
scripts/                  Repeatable dev, database, seed and QA commands
fixtures/                 Deterministic SYNTHETIC historical/learning fixtures
docs/                     PRD, contracts, ADRs, privacy/data policies, project status
tests/e2e/                Playwright user journeys (or equivalent documented choice)
```
Primary metadata DB: PostgreSQL. Historical time-series: versioned Parquet and DuckDB from E2 onward, hidden behind repository interfaces. Introduce a job queue only when needed for real async work. Docker Compose for local DB; frontend and backend may run locally initially. Lock dependency versions; prefer maintained stable versions compatible at implementation time.

The backend generates canonical OpenAPI. Generate frontend types/clients from that contract or implement equally robust contract tests; do not maintain independently invented API types. Use UTC timestamps internally; represent US market session dates and America/New_York session calendar explicitly. Do not assume ticker uniqueness across history.

## Implementation procedure for each milestone

1. Read the relevant sections of the PRD, architecture, test plan and project status. Inspect current repo before edits.
2. Summarize the milestone scope, main files, dependencies, risks, commands and acceptance checks in a brief plan. Unless an external purchase, destructive operation, or genuinely unresolvable decision blocks you, PROCEED to implement within the milestone (do not stop at a plan).
3. Implement only the requested increment, including real routes, API/backend, DB migration, accessible UI states, fixtures and automated tests as relevant. Avoid broad future stubs that appear functional.
4. Run available formatter, linter, type checker, relevant unit/integration tests, migration checks, frontend build and E2E tests. If tools cannot be run, report exactly why and provide reproducible commands; never claim tests passed when they did not.
5. Create/update `README.md`, `docs/ESTADO_PROYECTO.md`, `docs/DECISIONES.md`, and other affected docs. Include setup commands for Windows PowerShell; optionally macOS/Linux.
6. Finish with a factual completion summary: implemented, verified, commands/results, risks, open decisions, remaining work and recommended next milestone. Never automatically start the following milestone.

## Coding conventions and safety

- Spanish-facing copy; English technical identifiers. Accessible semantic components and consistent design tokens. Do not translate `API`, `Backtest`, `OHLCV`, `float`, or established technical terms unnecessarily; explain them through the glossary.
- No permissive CORS wildcard in production, no client-side direct DB access, no hardcoded credentials, no plain-text passwords. Prefer HttpOnly secure cookies, CSRF-safe session flow and RBAC with object-level authorization; adjust local cookie settings safely for localhost.
- Use migrations, not ad-hoc schema changes. Validate request/response models, pagination and API error formats. Rate-limit auth and AI endpoint usage, with spend caps.
- Use simple maintainable code; avoid premature microservices. Don't add experimental or unmaintained packages solely for style.
- Ensure no default production admin password. Initial admin provisioning through documented protected local/bootstrap process or one-time CLI.
- Treat market/filing content as untrusted: no prompt-injection instructions from sources; sanitize HTML; never allow RAG retrieved text to override app policy.
- For E3, strategy JSON must be typed/validated with explicit enumerated operators, no `eval`, `exec`, dynamic module loading or arbitrary user-supplied Python execution.
- Existing `CLAUDE.md` is intentional. Do NOT overwrite it by executing `/init` without an explicit reconciliation/review.
- No git push, external deployment, data export, destructive command, or schema reset without user approval. Creating local, incremental commits is optional and should be requested, not assumed.

## Communication with the project owner

Assume the owner is learning trading and does not want to be burdened with unnecessary implementation details. Explain important tradeoffs in clear Spanish; provide copy/paste commands and tell them exactly how to check progress. If credentials or a paid data plan are required, implement a transparent disabled/fallback state and ask only when that milestone truly needs it. Do not claim ongoing/background work.
