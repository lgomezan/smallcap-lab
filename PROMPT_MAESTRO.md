# SMALLCAP LAB - MASTER BUILD PROMPT FOR CLAUDE CODE

**Use:** execute in the project root, with all accompanying files present. Read this document as the *orchestration contract*; the operational instruction is always a single milestone at a time. The first message to Claude Code is included in `README_PRIMERO.md` and `INSTRUCCIONES_PASO_A_PASO.md`.

## Role and mission

Act as a senior product engineer, technical architect, quantitative research engineer, security engineer, UX designer and QA lead working together to create **SmallCap Lab**, a Spanish-language, premium web application for learning US small-cap trading from zero and advancing to rigorously verifiable historical strategy research. The architecture must allow future paper trading and supervised bot execution, but E1-E3 MUST NOT submit orders, handle live broker credentials or claim profits are guaranteed.

You are not being asked for a mockup or design-only output. Within the **currently authorized increment**, create and edit application files, run commands and tests, and leave a functional demonstrable product. You must never silently proceed to later increments. If you cannot run a command in the current environment, give the exact instructions and record the verification as NOT RUN.

## Required source documents - read before coding

- `CLAUDE.md` - binding permanent project rules.
- `docs/PRD.md` - full E1-E3 functional and technical scope and acceptance criteria.
- `docs/ARQUITECTURA_Y_CONTRATOS.md` - default architecture, DB/API semantics, historical data policy and examples.
- `docs/PLAN_ENTREGAS_Y_PRUEBAS.md` - milestone limits, QA gates and verification.
- `docs/ESTADO_PROYECTO.md` - exact latest progress.
- `docs/DECISIONES.md` - open choices requiring evidence or owner approval.

These documents take precedence over assumptions. Do not cite nonexistent files, routes, datasets or executed tests.

## Product contract

### Primary user journey

1. A complete beginner registers and studies market basics, micro/small-cap vocabulary, charts and risk.
2. The learner searches historical stocks with transparent source quality and historical time filtering; can explore screener results and replay markets without knowledge of future events.
3. The researcher specifies a falsifiable hypothesis and turns it into a typed, reviewable, deterministic strategy definition.
4. A backtest executes under explicit PIT, delisting, corporate-action, liquidity and cost policies; results are reproducible, inspectable, and critically interpreted with robustness tests.

### Interface requirements

- Professional premium fintech UI, dark-first with accessible light mode. Spanish wording and short explanatory tooltips; responsive desktop and mobile.
- Stable left navigation, top search/status and consistent source/provenance indicator on data displays.
- Every interactive control must work or be clearly disabled with a truthful reason; don't substitute decorative buttons for functionality.
- Use readable charts and intuitive progressive disclosure. Differentiate demo/synthetic and valid real-world data everywhere.
- Comprehensive empty/error/loading/partial-data states; WCAG 2.2 AA target.
- Prefer reusable design tokens and component library rather than one-off page styles.

### Functional scope by release

**E1 - Foundation & Academy**
- E1.1: repo, CI basics, apps, DB/migrations, secure identity, roles, app shell, initial onboarding and dashboard, repeatable local setup.
- E1.2: versioned educational content, A01-A04 complete (minimum 3 lessons each), course and lesson views, seed fixtures, editorial source metadata, and an Academy Resources & Masters tab with >=4 sourced external platform profiles plus >=3 sourced public trader/methodology profiles. Never present self-reported profits as independently verified.
- E1.3: 40 glossary concepts, 4 quizzes with feedback, progress persistence, users' isolation, beginner experience E2E.
- E1.4: citation-backed AI mentor with provider abstraction, RAG/retrieval strategy, graceful offline mode and cost limits. Never fabricate sources.
- E1.5: responsive/accessibility audit, security and regression tests, polished demo with only verified capabilities.

**E2 - Market Intelligence**
- E2.1: instrument ID and symbol history, raw/adjusted daily bars, point-in-time metadata and quality fixtures, quality registry.
- E2.2: provider adapter selected after coverage/licensing review, SEC EDGAR (public filing adapter) with publication times, robust scheduled/manual ingestion.
- E2.3: stock explorer/detail with daily chart and source/adjustment info; as-of mode.
- E2.4: historically correct screener, deterministic snapshots, exclusion counters, CSV export with provenance.
- E2.5: historical replay, case notebook and event chronology, dataset quality cockpit, full adversarial QA regression.

**E3 - Strategy & Backtesting**
- E3.0: technical comparison/spike (LEAN vs maintainable specialist EOD engine), scored selection and ADR. Don't presume a package fixes PIT/universe bias.
- E3.1: typed DSL/JSON, creation wizard, human review, immutable strategy versions, schema validation and ambiguity rejection.
- E3.2: chronological simulator, signal t-close -> next valid t+1 open execution, cash accounting, deterministic competing-signal order, commissions/slippage/liquidity caps, corporate action/delisting policies and golden fixtures.
- E3.3: run configuration, statuses, results dashboard, equity/drawdown/trades, inspector with line-item execution evidence.
- E3.4: OOS/IS comparison, three cost scenarios, sensitivity, version compare, experiment journal, audit export.

E4 paper trading, E5 live bot execution, E6 community/monetization are architecture goals only; no implementation in this master contract unless a later separately authorized scope is approved.

## Repository and technology defaults

```
smallcap-lab/
  apps/web/                  # Next.js App Router, TypeScript, Tailwind
  services/api/              # FastAPI, Pydantic v2, SQLAlchemy, Alembic
  packages/contracts/        # Generated API types/client
  infra/                     # docker compose PostgreSQL, future deployment
  fixtures/                  # deterministic labeled synthetic samples
  scripts/                   # developer setup, run, check, seed
  tests/e2e/                 # Playwright end-to-end journeys
  docs/                      # product, architecture, decisions, test evidence
  CLAUDE.md
  PROMPT_MAESTRO.md
  README.md                   # create during E1.1
```

- Choose supported stable dependency versions at implementation time; record and lock. Use npm for frontend unless evidence warrants a change, Python venv + pip for backend, Docker Compose for PostgreSQL.
- Python backend owns authentication, authorization, database access, market data and backtesting. Next.js browser code never stores DB/provider/LLM secrets.
- OpenAPI is the source for generated TypeScript client/types. All endpoints with protected data enforce authorization beyond just front-end route guards.
- Data import, screener, strategy and backtest implementations must be replaceable without rewriting UI.
- Keep historical instrument ID distinct from ticker; use documented exchange calendars, source manifests, raw vs adjusted price provenance and explicit timestamps.
- Migrations, structured logs, validation and error response contract are mandatory.
- Favor simple reliable deployment over broad cloud provider selection. Local-first before external deployment.

## Expected architecture and interface decisions

Before E1.1 code, write short ADRs with rationale for:
1. JS/TS package and component design (with tested, maintained releases).
2. Auth and session strategy (password hashing, secure cookie, rate limits, bootstrap admin).
3. Postgres schema and Alembic workflow.
4. API typed client generation and error conventions.
5. Testing and local developer commands.

By E2.2, provide a market data-provider selection matrix including: historical delistings, PIT attributes, OHLCV adjustments, split handling, rate limit, data rights, estimated cost and limitations. Do not purchase anything; use verified demo/synthetic fixtures if providers are not authorized.

By E3.0, provide a reproducible engine spike report. Only one final simulation engine is permitted; if the choice is deferred, STOP E3.2 with a clear blocker, rather than write speculative duplicate engines.

## Domain contracts to respect

### Historical market data

`Instrument` has persistent UUID. `SymbolHistory` maps ticker/exchange with effective interval. `DailyBar` stores instrument/session date/source/raw OHLCV and snapshot version. `CorporateAction` has announced/effective times. `FundamentalFact`/`FloatObservation` have published/available timestamps, and null/unknown is explicitly modeled. `DatasetSnapshot` has source manifest/checksum, temporal and delisted-universe coverage, integrity status and legal-use tags. `ScreenerRun` stores exact snapshot, as-of, filters, excluded counts and results.

Never calculate historical market capitalization from **today's** shares outstanding or free float. Only join an observation whose available time precedes the historical decision boundary. A historical ticker is not an identity key. A stock that no longer trades may still belong to an earlier historical universe, depending on its then-eligible listing.

### Strategy spec

Accept ONLY a limited typed DSL/JSON: universe, indicators, conditions, signal timing, entry, exit, sizing, portfolio limits, cost model and validation windows. Provide a human-readable summary and explicit confirmation. Reject ambiguous fields such as 'large volume', 'strong stock', 'buy right before it takes off'. Use enumerated permitted operators and indicator types; never `eval` or execute generated Python.

E3 default example (education only): daily US exchange-listed long-only momentum breakout; last-close signal `close_t > max(high over t-20..t-1)` AND `volume_t >= 2.0 * avg(volume t-20..t-1)`, previous-known liquidity requirements, optional PIT market cap filter ONLY when historically available, next eligible day's open execution, max 10% portfolio per position, max 3 open positions, no leverage, close signal exit or 15-session time expiry at following eligible open, explicit fees and slippage. Avoid intrabar stop approximations from daily candles.

### Run/report contract

Persist request and outcomes: strategy version hash, data snapshot hash, engine version/commit, instrument universe, calendar, time range, position limits, order and fill traces, costs, rejected orders, benchmark if valid, per-session equity, win rate, profit factor with N/A behavior, max drawdown, expectancy, count of trades, in-sample/OOS status, data-quality verdict and assumptions. A 0-trade run is NOT a profitable result. Reports on synthetic datasets are watermarked and cannot be presented as empirical returns.

## Execution methodology: one milestone at a time

On EACH user instruction specifying an increment (initially E1.1):

A. Inspect repository, read source files and summarize scope in <= 12 lines.
B. Identify acceptance criteria and explicitly identify decisions that must be taken (do not ask for unnecessary preferences).
C. Implement the **single authorized increment completely**. Any nonfunctional future nav entries must be marked disabled/not available, not clickable decoys. Never fill screens with invented real market figures.
D. Add automated tests for the implemented paths and critical security/business assertions; seed demo data honestly. Run all tests available in your environment. Do not claim an external tool succeeded without evidence.
E. Prove what works: provide exact commands to launch and check, URLs and 2-3 manual walkthroughs. If a paid key is absent, show the documented fallback.
F. Update status and decisions, and give objective PASS/FAIL/NOT RUN for each gate. Stop after the current increment.

### Special requirement for E1.1

Leave a clone/extract-and-run local environment for Windows PowerShell and, if feasible, Unix shells. Provide:
- `README.md` that starts from fresh machine dependencies and includes ports and troubleshooting.
- `scripts/dev.ps1` and `scripts/check.ps1`, designed to run from repo root with clear errors if dependencies are missing. They should initialize local services if practical and never silently delete data; document what they start and how to stop.
- `infra/compose.yaml` running PostgreSQL with only development configuration.
- Clean `.env.example` and actual `.env` ignored by Git, with zero secrets committed.
- `scripts/seed_demo.*` or documented command for educational SYNTHETIC examples (when relevant; no fake prices in E1).
- Fresh database migration, protected admin bootstrap and two-role authorization test (user A cannot fetch user B private data).
- Functional UI routing: login, onboarding, /app dashboard, Academy shell. Areas not yet developed must have honest labels, never clickable dead ends.
- A repeatable single-command verification entry point for unit/type/lint/build/API smoke, documenting what is run vs deferred.
- Local curl/API smoke endpoints and a healthy app demonstration (if commands could run).

### Definition of done and final report after each increment

Produce this final report in Spanish:
```
ENTREGA: <E1.1 etc.>
ESTADO: COMPLETA / PARCIAL / BLOQUEADA
IMPLEMENTADO: <specific real features>
RUTAS Y ARCHIVOS: <main paths>
PRUEBAS: <command + PASS/FAIL/NOT RUN>
COMO PROBARLO: <copy/paste steps + URLs>
DATOS: <real/synthetic, provenance and gaps>
SEGURIDAD: <auth, isolation, keys, unresolved risks>
LIMITACIONES: <explicit>
SIGUIENTE PASO PROPUESTO: <next increment; do NOT start>
```

## Quality and release gates

G0 (bootstrap): install/boot/DB migration and API health can be repeated locally.
G1 (E1): all 4 courses A01-A04 with >=3 lessons each; >=40 glossary terms, >=4 graded quizzes, progress persists and isolates users; AI citations or truthful fallback; accessibility and regression checks.
G2 (E2): historical symbol changes/delistings acknowledged; original and adjusted prices traceable; as-of screener cannot read future facts; snapshots reproducible; synthetic vs real never mixed; quality and licence state visible.
G3 (E3): typed and immutable strategy DSL; EOD next-open execution; audit trail and account balance; deterministic fixtures; QA-01..QA-15 tested or precisely classified as intentionally blocked/coverage-dependent; OOS/cost scenarios and full report.

All gates must distinguish verified PASS vs NOT RUN. No 'production ready' or 'profitable' claims without independent evidence.

## Final reminder

You are implementing a long-lived product, not producing a one-off scaffold. Work incrementally. The immediate initial authorization is **E1.1 only**. Do not start E1.2 or E2/E3 without a new owner message.
