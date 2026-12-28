# SmallCap Lab - delivery plan, quality gates and test strategy

## 1. General delivery rules

- Work sequentially in small authorized increments, beginning with **E1.1**. Each increment must be demonstrable, tested and documented before moving on. A green placeholder screen is not delivered functionality.
- Status values: PASS = executed with recorded evidence; FAIL = executed and failed; NOT RUN = not executed; BLOCKED = prevented by dependency. Never report PASS based on reasoning alone.
- After each increment update `docs/ESTADO_PROYECTO.md` and write `docs/TEST_EVIDENCE.md` with commands/results, failures and limitations.
- Never request/purchase paid accounts merely to complete a demo; complete an honest offline fixture/fallback first.

## 2. Milestones and acceptance contracts

### E1.1 - Platform foundation and first accessible user flow

**In scope**
- Monorepo with production-oriented frontend/backend tooling; clear version locks and README.
- Next.js responsive Spanish-language dark-first design system, navigation and E1-enabled routes.
- FastAPI boot, PostgreSQL service, SQLAlchemy models/migrations, OpenAPI typed frontend integration.
- Auth: login, logout, opt-in registration (off by default), user role, basic onboarding; no known insecure admin password.
- Dashboard with real per-user states; Academy shell with truthful empty/not-yet-published content.
- PowerShell developer scripts (`scripts/dev.ps1`, `scripts/check.ps1`) and documented exact ports and stop procedure.
- Auth unit/integration tests and user isolation test; CI workflow if repository has git (do not push).

**Pass when**
1. A new local environment can follow README and start DB, API and web without hand-edited source code.
2. API health endpoint responds; migrations apply to empty DB and schema is consistent.
3. Admin provision uses secure local CLI/one-time setup, not a committed default password.
4. Login and logout work; roles are server enforced; A cannot read B's private state.
5. Real frontend pages load with meaningful loading/error/empty states and mobile layout.
6. lint/typecheck/unit/integration/build run or are honestly marked NOT RUN.
7. `docs/ESTADO_PROYECTO.md` accurately says E1.1 completed (and E1.2+ not started).

### E1.2 - Real educational content

- Versioned editorial content store, source records and seed.
- A01-A04 fully written with >=3 useful lessons each, examples/exercises/risks.
- Course catalog, lesson detail, source access and content administration path as needed.
- Academy Resources & Masters library: >=4 curated external platform cards and >=3 public methodology/profile cards, each with sources, review date, fit, limitations and no unverified profit claims.
- Server tests for published vs unpublished content and content versions.

Pass when lessons are real, clear Spanish educational content and available through live API and UI, not text placeholders; tool and trader resources are verifiable and acknowledge limitations.

### E1.3 - Glossary, quizzes, progress

- >=40 accurate glossary entries with linked topics and source notes.
- >=4 evaluated quizzes with feedback and explainable answer rationale.
- Persistent per-user progress and completion indicators.
- E2E journey from onboarding to completing a module and reloading progress.
- Object ownership/quiz abuse tests.

Pass when two distinct users have distinct correct persisted progress and attempts.

### E1.4 - Contextual tutor

- Provenance-aware knowledge retrieval from curated content; model provider abstraction.
- Citation links back to exact versioned source/lesson; meaningful 'unknown' response for missing evidence.
- Rate limiting, API usage caps, safe prompt handling and injection resistance.
- Clear offline/disabled fallback when no real LLM API is configured.

Pass when user asks for a term and the tutor gives sourced explanation (if configured), cannot leak secrets/user B data, and does not invent a market fact if source unavailable.

### E1.5 - E1 quality/UX gate

- Keyboard access, contrast, mobile layout, error recovery, real demo script and security regression checks.
- Update architecture and user documentation. No premature E2 functionality claimed.

### E2.1 - Historical domain and quality synthetic fixtures

- Durable instrument UUID, symbol periods, daily raw prices, corporate actions, PIT model.
- Data snapshot, source metadata, quality validator and adversarial deterministic fixture containing changes/delistings/gaps/splits.
- Tests for quality classification and PIT filtering.

### E2.2 - Adapter, ingestion and legal provenance

- Documented provider comparison, selected adapter (or verified offline-only mode), SEC EDGAR filing adapter, rate limiting/idempotence.
- Per-provider rights/coverage limits; no public resale or redistributed data without license proof.

### E2.3 - Instrument explorer

- Daily chart, source legend, splits/adjustments and correct as-of symbol presentation.
- Tests: no future event/label/info leakage; no confusion between ticker and persistent ID.

### E2.4 - Screener and immutable snapshots

- Filters use historically available values; filters on absent PIT data exclude with explanation.
- Exact snapshot/replay, configurable date, exclusion counts and CSV export.
- QA-02/03/08/13 etc.

### E2.5 - Replay, notebook and E2 end-to-end QA

- Replay does not reveal future bars or outcome via chart labels/scaling.
- Cases and personal notes protected by ownership; dataset-quality view.
- E2 demonstration on synthetic fixture plus real dataset if licensed/available.

### E3.0 - Simulation engine technical spike

- Use SAME deterministic fixture to evaluate LEAN and limited Python EOD engine (or document why a candidate cannot be tested).
- Score PIT/universe constraints, execution chronology, audit, corporate actions, tests, deployment and license.
- Commit ADR and select ONE engine before E3.2.

### E3.1 - Strategy wizard and validated specification

- Strict typed DSL, human review, invalid/ambiguous rules flagged, immutable version diff and persistence.
- Security tests reject arbitrary code and out-of-scope instrument/timeframe/order types.

### E3.2 - Daily execution engine and golden tests

- Signal/next-session-open engine with chronological event ledger and cash arithmetic.
- Missing bar, gaps, split/delisting, liquidity, caps, multiple signals and cost scenarios all tested.
- Fixed fixture with manually derivable P&L and matching arithmetic in tests.

### E3.3 - Results, run management and trade inspector

- Run queued/running/succeeded/failed distinct; no phantom results on failed runs.
- Equity/return/drawdown/PF/win rate/expectancy/cost dashboard and operation-level audit.
- Metric definitions explicit; N/A for insufficient observations.

### E3.4 - Robustness/reporting and end-to-end validation

- Locked out-of-sample interval, transparent comparison of IS/OOS, sensitivity, three cost scenarios and audit exports.
- Every run carries dataset and limits, with correct demo watermark.
- Incomplete historical universe yields explicit exploratory/blocked verdict; never 'winning strategy' badge.

## 3. Automated verification pyramid

| Layer | Tool suggestion | What it proves |
|---|---|---|
| Static/type/style | ESLint + TS TypeScript, Ruff + mypy/pyright where practical | Structural and typing quality |
| API unit | pytest + FastAPI TestClient | Validation, endpoints, auth |
| Database integration | pytest + throwaway PostgreSQL DB | Migrations, isolation, queries |
| Historical fixtures | pytest + deterministic synthetic fixtures | Temporal and data correctness |
| Backtest golden tests | pytest (manual expected results) | Orders, cash, fees, metrics |
| Browser E2E | Playwright | Real navigation, auth, learning, research |
| Build/package | npm run build; Python package check | Reproducibility and deploy readiness |
| UX/manual | Accessibility audit and responsive view | Readability, correct controls |

Use clean test fixtures, never actual account/API credentials. Keep DB migrations reversible or document irreversible operations. Put key quality guards into CI when appropriate.

## 4. Adversarial finance tests from PRD (QA-01..QA-15)

| ID | Assertion |
|---|---|
| QA-01 | No fill at same close after inspecting that close |
| QA-02 | Delisted historical instrument retained in appropriate as-of universe or critical limitation |
| QA-03 | Current market cap cannot satisfy absent historical cap |
| QA-04 | Splits adjust positions correctly or block unsupported simulations |
| QA-05 | Missing execution bar produces no invented trade |
| QA-06 | Order sizes cannot bypass known liquidity constraints |
| QA-07 | Higher slippage reduces or maintains net P&L for fixed fills; report changes coherently |
| QA-08 | Same strategy/data/engine manifest yields deterministic outcomes |
| QA-09 | User A cannot read user B data, including AI-assisted retrieval and export |
| QA-10 | Synthetic datasets and reports always watermarked |
| QA-11 | Signal ranking deterministic under limited cash |
| QA-12 | OOS segment not silently optimized after being inspected |
| QA-13 | Raw/adjusted price policies consistent and disclosed |
| QA-14 | Non-trading sessions and DST accounted for |
| QA-15 | Zero trades/zero losers show meaningful N/A, not inflated PF or win rate |

Certain QA tests are intentionally relevant only to E2/E3. E1 report should label them OUT OF SCOPE, not PASS. QA-07 assumes fixed fills/positions; if fees alter fills/position sizes, document test expectation appropriately.

## 5. Minimum developer commands and evidence

By the end of E1.1, create and document a repeatable root-level verification workflow, e.g.:
```
# PowerShell - actual scripts to be generated and tested in E1.1
.\scripts\dev.ps1
.\scripts\check.ps1
```

It is acceptable for `dev.ps1` to start only needed services and print commands/URLs for interactive frontend/backend processes if this produces a robust beginner workflow. The scripts must not falsely claim a server is running; show actual service health or tell the user exactly what remains to start. `check.ps1` should run the available quality checks and exit nonzero if a required check fails. Show missing installations explicitly rather than swallowing errors.

## 6. Increment closeout report

- Date, increment, scope, actual feature checklist.
- Commands and environment with PASS/FAIL/NOT RUN evidence.
- Screens/views demonstrated and URLs.
- Real vs synthetic data sources and limitations.
- Source files/commits changed and migration details.
- Open security/licensing/data issues.
- Recommendation for next single increment; do not execute it automatically.
