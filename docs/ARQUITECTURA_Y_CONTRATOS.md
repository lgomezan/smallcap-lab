# SmallCap Lab - Reference architecture and domain contracts v1

Status: proposed reference to validate in E1.1 and to revise through documented architecture decisions. PRD takes precedence for product expectations.

## 1. System boundaries

```text
 Browser / Next.js App Router (apps/web)
   |  authenticated requests, no provider secrets
   v
 FastAPI backend (services/api)
   +-- identity/roles/sessions
   +-- learning/content/quizzes/progress
   +-- knowledge/tutor/retrieval
   +-- marketdata/providers/PIT/query
   +-- screener/replay/notebook
   +-- strategy/DSL/versioning
   +-- backtest/engine/results
   |
   +-- PostgreSQL: users, metadata, ownership, versions, results
   +-- Parquet snapshots + DuckDB: daily bars/historical analytics (E2+)
   +-- bounded job runner: ingestion and backtest (E2/E3 only)
   +-- external data/SEC/LLM provider adapters (only after explicit setup)
```

Recommended repository layout:
```
apps/web/src/app/(public)/
apps/web/src/app/(app)/
apps/web/src/components/{ui,learning,market,strategy,backtest}/
apps/web/src/lib/{api,auth,formatting,design}/
services/api/app/{core,db,modules,providers}/
services/api/alembic/versions/
packages/contracts/
infra/compose.yaml
fixtures/{academy,market_synthetic,backtest_golden}/
scripts/
tests/e2e/
docs/{PRD.md,ARQUITECTURA_Y_CONTRATOS.md,PLAN_ENTREGAS_Y_PRUEBAS.md,DECISIONES.md,ESTADO_PROYECTO.md,DATA_POLICY.md,TEST_EVIDENCE.md}
```

Avoid duplicating business rules in frontend and backend. The API is the authorization and temporal-validation boundary. Start with a modular monolith, not microservices.

## 2. Authentication and multitenancy

- Use established password hashing (Argon2id or another vetted option), random tokens, HttpOnly SameSite cookies, CSRF control where relevant, per-environment Secure settings, and auth rate limiting.
- `users(id UUID, email UNIQUE, password_hash, status, created_at)`; `memberships(user_id, role)` or another compact RBAC schema; preferences stored per user.
- Seed/provision admin from a documented protected CLI, with no static well-known password.
- All user-owned notes, attempts, strategy specs, backtests, exports and AI threads are filtered by user ID in backend queries, never just hidden in UI.
- At minimum automated test: users A and B; A cannot enumerate, access or export any B record. Admin exceptions must be explicit and tested.
- Frontend will redirect anonymous visitors and show true failures (401, 403, 404); do not inadvertently disclose record existence in unauthorized responses.

## 3. E1 content entities and behavior

Suggested normalized core:

| Entity | Essential fields | Constraints |
|---|---|---|
| `Course` | id, slug, title, level, publication_state, version | Stable slug; draft vs published |
| `Lesson` | id, course_id, slug, order, content_version, objectives, body, source_ref | Versioned published content |
| `KnowledgeSource` | id, title, provider, url, published_at, checked_at, rights | Human-verifiable citations |
| `Quiz` | id, course_id, version | Published quiz version immutable |
| `Question` | id, quiz_id, text, type, choices, rationale | Correct choice stored server-side |
| `QuizAttempt` | id, user_id, quiz_id, answers, score, created_at | Immutable attempts, feedback |
| `LessonProgress` | user_id, lesson_id, status, updated_at | Upsert keyed by user+lesson |
| `GlossaryEntry` | id, slug, term, definition, example, risk_note, source_ref | >=40 curated terms E1 |
| `ReferenceResource` | id, type (PLATFORM/PERSON/METHOD), source_url, checked_at, summary, limitations, tags, source_refs | E1.2 verified external platform and trading methodology library |
| `MentorMessage` | user_id, conversation_id, role, source_refs, token_usage, version | Scoped and cost-controlled |

A01-A04 are actual educational modules with >=3 complete lessons per module, not placeholder titles; four quizzes have objective, explainable feedback; copywriting in plain Spanish. Reading time is descriptive, not an unverified learning outcome.

### Example E1 HTTP endpoints (adapt with ADR)

| Method/route | Scope | Authorization |
|---|---|---|
| `GET /health` | API liveness | Public, no secrets |
| `POST /api/v1/auth/register` | Create user (if enabled) | Rate-limited public |
| `POST /api/v1/auth/login` | Start session | Rate-limited public |
| `POST /api/v1/auth/logout` | Revoke session | Authenticated |
| `GET /api/v1/me` | Current user and role | Authenticated |
| `GET /api/v1/courses` | Published course catalog | Authenticated |
| `GET /api/v1/courses/{course_id}` | Curriculum | Authenticated |
| `GET /api/v1/lessons/{lesson_id}` | Versioned lesson | Authenticated |
| `PUT /api/v1/me/lessons/{lesson_id}/progress` | Upsert progress | Owner only |
| `GET /api/v1/glossary` | Search, pagination | Authenticated |
| `POST /api/v1/quizzes/{quiz_id}/attempts` | Grade quiz on server | Authenticated |
| `GET /api/v1/me/learning-dashboard` | Aggregated true progress | Owner only |
| `POST /api/v1/mentor/chat` | Mentor with citations | Auth + limits; E1.4 |

Responses should return predictable error object, e.g. `{ "error": { "code": "FORBIDDEN", "message": "...", "request_id": "..." } }`. Auth must not expose password hashes or session secrets. Generate TS client/types from OpenAPI, not hand-maintained mirror DTOs.

## 4. E2 instrument identity and point-in-time contract

| Entity | Required properties | Temporal constraint |
|---|---|---|
| `Instrument` | permanent UUID, instrument type, issuer refs, exchange | Never assume a ticker is permanent |
| `SymbolHistory` | instrument_id, symbol, exchange, valid_from, valid_to | Same ticker may refer to distinct instruments at different times |
| `DailyBar` | instrument_id, session_date, raw OHLCV, source_id, snapshot_id | `session_date` follows explicit exchange calendar; dataset immutable by version |
| `CorporateAction` | instrument_id, action_type, announced_at, effective_at, ratio/amount, source_id | Known only when available_at <= decision time |
| `FundamentalFact` | metric, period_end, value, unit, available_at, published_at, revision_id | Never use future revisions in a historical decision |
| `FloatObservation` | measured_value, valid_asof, available_at, source, quality | Null if unknown; never backfill present-day float |
| `DatasetSnapshot` | source, version, checksum, created_at, rights, coverage, status | Immutable manifest; fail-closed on corruption |
| `QualityReport` | snapshot_id, checks, severity, coverage, blocker_flag | Green status only after checks passed |

For any historical query/screen with cutoff `decision_at`:
- `record.available_at <= decision_at` is mandatory for information that had to be published/distributed.
- Historical attributes from snapshots created later may be used only if they faithfully represent previously available fields, with verified provenance and release dates. `ingested_at` is not a substitute for `available_at`.
- A financial report published at 16:01 ET is not known for a close-of-day strategy that decides at 16:00 ET.
- For daily bar signals, the day's final bar is available only after the session is complete; define the signal's timestamp explicitly.
- Splits and dividends need consistent price adjustment and position bookkeeping; don't mix adjusted indicator prices with raw theoretical execution without an explicit mapping.
- Calendar includes trading holidays and daylight-saving transitions; never assume a fixed UTC market-open time.

**Data-coverage policy**
- Display number of potentially eligible historical instruments, share with complete bars, share with verified delisted coverage, PIT fundamental availability and excluded counts.
- If the provider only returns today-listed symbols, backtests cannot claim survivorship-bias control.
- Never fill missing bars by carrying last price silently. A trading halt, delisting, absent source, and non-session have different meanings.
- Failing critical quality checks blocks authoritative strategy reporting; exploratory data remain available with a persistent, exported disclaimer if safe to inspect.

### Illustrative E2 endpoints

```
GET  /api/v1/market/instruments?query=...
GET  /api/v1/market/instruments/{instrument_id}?as_of=...
GET  /api/v1/market/instruments/{instrument_id}/bars?from=...&to=...&snapshot_id=...
POST /api/v1/screeners/runs
GET  /api/v1/screeners/runs/{run_id}
GET  /api/v1/screeners/runs/{run_id}/export.csv
GET  /api/v1/datasets
GET  /api/v1/datasets/{snapshot_id}/quality
POST /api/v1/replay/sessions
POST /api/v1/research/notes
```

Select routes/params consistently and document the final OpenAPI; the list is a target, not an instruction to implement all E2 endpoints during E1.

## 5. E3 strategy JSON DSL

Use a strict JSON schema (Pydantic and generated TS) with enumerated allowed operators, explicit indicator windows, defined input bars, and units. Reject arbitrary Python code, JavaScript expressions, external URLs, hidden indicators, ambiguous lookbacks and unbounded user execution.

Example conceptual shape (not validated final schema; implementation must produce a real schema):

```json
{
  "schema_version": "1.0",
  "metadata": { "title": "Daily Momentum Breakout", "hypothesis": "Test next-session continuation after a high-volume breakout" },
  "universe": { "exchanges": ["NYSE", "NASDAQ"], "instrument_types": ["COMMON_STOCK"], "max_positions": 3 },
  "timeframe": { "bar": "1d", "signal_time": "AFTER_REGULAR_SESSION_CLOSE" },
  "signals": {
    "all": [
      { "lhs": { "field": "close", "offset": 0 }, "op": "gt", "rhs": { "indicator": "prior_high_max", "lookback": 20, "exclude_current": true } },
      { "lhs": { "field": "volume", "offset": 0 }, "op": "gte", "rhs": { "indicator": "prior_volume_mean", "lookback": 20, "multiplier": 2.0, "exclude_current": true } }
    ]
  },
  "execution": { "entry": "NEXT_SESSION_OPEN", "exit": "NEXT_SESSION_OPEN_ON_EXIT_SIGNAL", "allow_short": false, "allow_margin": false },
  "sizing": { "max_position_fraction": 0.1, "max_positions": 3 },
  "costs": { "commission_per_order_usd": 0.0, "slippage_bps": 15 },
  "validation": { "in_sample_end": "2021-12-31", "out_of_sample_start": "2022-01-01" }
}
```

This illustrates shape and types, NOT a ready-to-execute complete strategy. Entry liquidity constraints, effective corporate-action policy, exit conditions, max duration, valid dates and dataset identity must be defined before it can be executed. Never silently fill those in a finalized strategy.

**Critical EOD semantics**
- Observe bar t only once it is complete. Evaluate signal then. Place order for next eligible session t+1 open (no look-ahead).
- For a gap from prior close to next open, the fill may be significantly different from signal price.
- If there is no valid trade/price at next session open, record no fill or an explicitly policy-driven retry/cancel; do not conjure a price.
- Size a position based on cash, price estimate from available information, limits and prior-known volume. Actual filled quantity/cost reconciled at execution time; reject orders that would exceed buying power.
- Multiple simultaneous signals use stable ranking (e.g. instrument UUID), with rationale and determinism.
- Intraday stop ordering cannot be reconstructed truthfully from daily high-low bar alone; exclude intrabar stops in the pilot.
- Split, dividend and delisting events either receive tested handling or cause an explicit run blocker/limitation; do not drop the losing instrument.

### Backtest provenance manifest

```
run_id, strategy_id, immutable_strategy_version_id, strategy_hash,
engine_name, engine_version, code_commit_or_build_hash,
dataset_snapshot_id, dataset_manifest_sha256, universe_membership_version,
US_exchange_calendar_version, timezone, date_range, warmup_rules,
initial_cash, cost_assumptions, liquidity_rules, random_seed_if_any,
created_at, run_status, data_quality_verdict, synthetic_flag
```

Required artifacts: orders, accepted/rejected reasons, fill ledger, position snapshots, per-session portfolio equity, net commissions/slippage, closed trades, open positions, benchmark if legitimate, metric definitions and N/A reasons, scenario changes and full exportable audit manifest.

### Illustrative E3 endpoints

```
POST /api/v1/strategies
POST /api/v1/strategies/{id}/versions
GET  /api/v1/strategies/{id}/versions/{version_id}
POST /api/v1/backtests/runs
GET  /api/v1/backtests/runs/{run_id}
GET  /api/v1/backtests/runs/{run_id}/orders
GET  /api/v1/backtests/runs/{run_id}/trades
GET  /api/v1/backtests/runs/{run_id}/equity
GET  /api/v1/backtests/runs/{run_id}/audit-export
POST /api/v1/backtests/comparisons
```

## 6. Observability, operations, cost controls and security

- APIs: structured logs with request ID, error category, latency; redact access tokens, keys, passwords, session cookies, user prompts where sensitive.
- Dataset ingestion and simulation: job ID, stage, progress, final status and resumable idempotent ingestion; no fake progress bars.
- Strict monthly/project API call budgets for external data and LLM; display availability and fallback rather than secretly spending.
- All fixtures are recorded as synthetic with provenance and checksum; never reuse in a real-return claim.
- Separate local/demo/test/prod configuration. Local passwords and secrets never used in public deployment.
- Explicit security review before inviting external users; separate legal review before offering paid data, public redistribution, live order routing or managed strategies.

## 7. Architectural decision gates

- **E1.1**: decide session strategy, backend/DB migrations, frontend contract/code generation, local scripts and tests.
- **E1.4**: select LLM access and RAG retrieval implementation with source citation and fallback, budget approved by owner before real calls.
- **E2.2**: verify vendor coverage for US delisted universe, historical symbols, splits, PIT market cap, source dates, license and cost. If unverified, use synthetic/demo and prominently label lack of validation.
- **E3.0**: spike LEAN vs limited specialist EOD engine with identical deterministic fixtures and score reproducibility, PIT support, corporate actions, tests, operational complexity and rights. Document one chosen solution.

Documentation must be updated as implementation uncovers real constraints; do not leave architecture promises undocumented as delivered.

## 8. As built at the end of E1

Sections 1-7 remain the reference. This is what exists today and where it differs; reasons are in `DECISIONES.md`.

| Topic | Reference | As built |
|---|---|---|
| API modules | `identity`, `learning`, `knowledge` | `identity`, `account` (export), `content`, `learning`, `mentor`, `system` |
| Course, lesson, quiz, glossary and resource tables | One table each | `content_items` + `content_versions` (typed JSON by `kind`), `knowledge_sources` |
| `Course` / `GET /api/v1/courses` | Stored entity | Fixed A01-A12 plan in code; `GET /api/v1/academy/modules` |
| Roles | `memberships` or compact schema | One `role` column in `users` |
| `MentorMessage`, `conversation_id` | Threads | Independent question and answer: `mentor_exchanges`, `mentor_citations`; spend in `mentor_usage` |
| Browser to API | Not specified | Same origin through the web proxy, no CORS; nonce-based script policy |
| Account | Not specified | `PUT /me/password`, `GET /me/export`, `POST /me/deletion` |
| Job runner, real market prices | E2+ | Not started |
| Password recovery by email | PRD E1-P01 | Not built: needs an email service. Console command instead |

## 9. As built in E2.1

| Topic | Reference | As built |
|---|---|---|
| Module | `marketdata/providers/PIT/query` | `market`: `calendar`, `dataset`, `bars` (Parquet + DuckDB), `pit` (pure as-of functions), `quality`, `synthetic`, `service`, `router`. No provider interface until E2.2 |
| `Instrument` | Type, issuer refs, exchange | Only the permanent identity. Type and CIK are in `snapshot_instruments`; exchange is in `symbol_history` |
| `SymbolHistory` | - | Also carries the historical name. `valid_to` is the last day included |
| `CorporateAction` | Type and ratio | `split` (`shares_before`, `shares_after`), `cash_dividend`, `delisting`, `suspension`, `resumption` |
| `DailyBar` | `snapshot_id` column | One file per snapshot; known at the close of its session |
| `FundamentalFact.revision_id` | - | `revision`, an integer |
| `as_of` | Optional in the example | Mandatory, with time zone |
| Blocked snapshot | Exploratory with disclaimer if safe | Not served at all (409); its quality report is |
| Routes | §4 | `GET /market/calendar`, `/market/instruments`, `/market/instruments/{id}`, `/market/instruments/{id}/bars`, `/datasets`, `/datasets/{id}/quality` |

## 10. As built in E2.2

| Topic | Reference | As built |
|---|---|---|
| Module | `providers/` | `modules/ingest`: `fetching` (rate, retries, archive), `provider` (interface), `simulated`, `sec`, `service` (run, resume, replay), `catalogue`, `console` |
| Provider interface | Search, OHLCV, listing dates, actions, metadata, fundamentals | `MarketDataProvider`: `instruments`, `bars`, `actions`, `facts`, `floats`, `source_gaps`. Search stays in our own database |
| SEC | Separate connector | Filing list per CIK, older files included. No XBRL facts nor document texts |
| Incremental updates | PRD 10.2 | SEC: only new or changed filings are saved. Prices: each update is a complete new snapshot; partial downloads depend on the vendor |
| Tables | - | `ingestion_runs`, `raw_captures`, `sec_filings` (the last two reject updates) |
| Routes | - | `GET /sec/issuers/{cik}/filings` (requires `as_of`), `/admin/data-sources`, `/admin/ingestions` |

## 11. As built in E2.3

| Topic | Reference | As built |
|---|---|---|
| Pages | `/market`, `/market/symbol/:instrumentId` | The same. State lives in the address: `fecha`, `datos`, `q`, `pagina`, `periodo`, `precio` |
| `GET /market/moments/{day}` | - | Day → moment of its close, with the sessions before and after |
| `GET /market/instruments` | - | Adds `universe` (counts as of the moment) and `former_symbols` |
| `GET /market/instruments/{id}/bars` | Raw and adjusted | `price_basis=raw` (default) or `split_adjusted`; `adjusted_for` lists the splits applied |
| `GET /datasets` | - | Adds `universe_complete` |
| Default dataset | - | The newest version of each source that is not blocked; those with a complete universe first |

## 12. As built in E2.4

| Topic | Reference | As built |
|---|---|---|
| Module | `screener` | `modules/screener`: `engine` (pure), `service`, `router` |
| Question | - | `ScreenerDefinition`: enumerated fields with inclusive limits, `match` all/any, flags to leave out, order. No expressions |
| Routes | §4 | `POST /screeners/preview`, `GET` and `POST /screeners/runs`, `GET` and `DELETE /screeners/runs/{id}`, `POST .../verification`, `GET .../export.csv` |
| Table | `ScreenerDefinition`, `ScreenerRun` | `screener_runs` holds both; it rejects updates. Migration `0007` |
| Reproducibility | Snapshot, engine, parameters | `result_sha256` over snapshot checksum, calendar, moment, definition, `ENGINE_VERSION` and the whole answer |
| Pages | `/market/screener` | The same, and `/market/screener/runs/:id` |

## 13. As built in E2.5

| Topic | Reference | As built |
|---|---|---|
| Replay | `POST /replay/sessions` | `POST /research/cases` opens it; `POST /research/cases/{id}/advance` reveals 1 to 20 sessions. Prices come from the market routes at the moment of the case |
| Notes | `POST /research/notes` | `GET` and `POST /research/cases/{id}/notes`, append-only, with `base_revision` against lost updates |
| Tables | - | `research_cases`, `research_notes` (rejects updates), `dataset_blocks`. Migration `0008` |
| Timeline | - | `GET /market/instruments/{id}/timeline`: actions, every revision of facts, and SEC filings when the source gives the CIK |
| SEC filings | - | `GET /sec/issuers`: downloaded companies, with names as seen today. `GET /sec/issuers/{cik}/filings?as_of=`: what was public then |
| Blocking | `QualityReport.blocker_flag` | Also `PUT` and `DELETE /admin/datasets/{id}/block` |
| Pages | `/market/replay/:caseId`, `/research/*`, `/datasets*` | `/market/cases`, `/market/cases/:id`, `/market/quality`, `/market/quality/:id` |
| Provider settings (E2-P09) | Activation, credentials, quotas | Read-only state for administrators. Credentials are only environment variables |

## 14. As built in E3.1

| Topic | Reference (§5) | As built |
|---|---|---|
| Module | - | `modules/strategy`: `dsl` (contract), `describe` (words, differences, problems), `ideas` (fixed patterns), `templates`, `service`, `router` |
| Conditions | `lhs`, `rhs` with an indicator name | `left`, `op`, `right`. Operands: `bar`, `rolling`, `change`, `number`. `includes_today` is mandatory |
| `max_positions` | In `universe` and `sizing` | Once, in `portfolio` |
| Costs | One slippage | Commission and three slippages: optimistic, base and stress |
| Validation | Two dates | `snapshot_id` and four ordered dates |
| Routes | `POST /strategies`, versions | Also `GET /strategies/templates`, `POST /strategies/ideas`, `POST /strategies/review`, `GET .../changes`, `DELETE`. A version is identified by its number |
| Tables | - | `strategies`, `strategy_versions` (rejects updates). Migration `0009` |
| Pages | Library, idea, wizard, review | `/strategies`, `/strategies/new`, `/strategies/:id`, `/strategies/:id/edit`. The idea and the review are steps of the wizard |
| Execution | `/backtests/*` | See §15 |

## 15. As built in E3.2

| Topic | Reference (§5) | As built |
|---|---|---|
| Module | - | `modules/backtest`: `tape` (history with a clock), `engine` (cash, orders, positions), `rules` (reads the DSL), `service` (snapshot, checks, manifest), `console` |
| Boundary | - | `engine` and `rules` are pure. They only see a `Tape`, which raises `LookAhead` for anything after its clock |
| Arithmetic | - | Prices are whole ten-thousandths of a dollar, comparisons use exact fractions, cash is decimal with 40 digits. No floats |
| Output | - | `orders` (also the rejected ones), `ledger`, `trades`, `sessions`, `open`. Plain JSON with a SHA-256 |
| Manifest | List of fields | All of them, plus the label, `exploratory_only`, the part of the period and the cost scenario |
| Period | - | In-sample only until E3.4 (see §17) |
| Routes and tables | `/backtests/*` | Added in E3.3 (§16). Console: `python -m app.cli backtest` |
| Dataset | - | A `delisting` may carry the amount paid. Migration `0010` |

Rules and a worked example: `docs/MOTOR_DE_BACKTEST.md`.

## 16. As built in E3.3

| Topic | Reference (§5) | As built |
|---|---|---|
| Module | - | `modules/backtest`: `runs` (use cases), `worker` (queue), `metrics` (pure), `words` (Spanish texts), `router` |
| Tables | - | `backtest_runs`, `backtest_results` (immutable, by trigger). Migration `0011` |
| Queue | Job queue only if needed | PostgreSQL with `SKIP LOCKED`, one thread in the API lifespan (`SCL_BACKTEST_WORKER`) |
| States | - | `queued`, `running`, `succeeded`, `failed`, `cancelled`. A heartbeat finds lost workers; an attempt number keeps a late one from writing |
| Routes | `/backtests/*` | `POST` and `GET /backtests`, `GET` and `DELETE /backtests/{id}`, `/cancel`, `/orders`, `/trades`, `/trades/{number}`, `/export` |
| Run config | Dates, capital, costs | Version plus cost scenario. Everything else belongs to the version |
| Period | - | In-sample only until E3.4 (see §17) |

## 17. As built in E3.4

| Topic | Reference (§5) | As built |
|---|---|---|
| Module | - | `modules/backtest`: `nearby` and `verdict` (pure), `looks` (seen dates), `lab` (robustness, comparison, audit), `journal` |
| Tables | Experiment journal | `backtest_looks` and `experiment_entries`, both append-only by trigger. `backtest_runs` gains `part`, `change_path` and `change_value`. Migration `0012` |
| Final test | Locked OOS | `POST /backtests` with `part` and `confirmed`. Codes `NOT_READY`, `NOT_CONFIRMED`, `ALREADY_OPENED` |
| Seen dates | - | Written with the result, in the same transaction. No foreign key to the run or the strategy: only deleting the account removes them |
| Sensitivity | Nearby parameters | `POST /backtests/sensitivity`. The server fixes the values. In-sample, base costs |
| Reading | - | `GET /backtests/robustness`, `/compare` (2 to 4 runs), `/journal` |
| Exports | Audit | `/compare/export.csv`, `/audit` (JSON), `/audit/report.md` |
