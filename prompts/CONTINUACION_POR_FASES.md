# SmallCap Lab - prompts to continue AFTER each completed milestone

**How to use:** choose ONE block. Paste into Claude Code while working in the same `smallcap-lab` project directory. Do not use a later prompt until the previous milestone has passed its acceptance tests. Every request inherits the permanent root `CLAUDE.md` instructions and `PROMPT_MAESTRO.md`. Feel free to interact with Claude in Spanish.

## Universal milestone instructions

Every milestone prompt below also implies:
- Read `CLAUDE.md`, `PROMPT_MAESTRO.md`, the relevant PRD sections, `docs/ESTADO_PROYECTO.md`, `docs/DECISIONES.md` and any implemented code.
- Operate only on the requested increment; never silently move to the next.
- Implement actual functioning features, integration with backend/persistence, real error/empty states, documentation and automated tests; no clickable mock-only experience.
- Run tests that are available, state PASS/FAIL/NOT RUN and preserve evidence in `docs/TEST_EVIDENCE.md`.
- Update status, architecture and decision records; explain exactly how a beginner can verify the result locally.
- No paid vendor access or deployment without permission; label synthetic data; no real brokerage integrations.

## E1.2 - Courses, lessons, content

```text
Continue SmallCap Lab with E1.2 ONLY. Read project rules, PRD section 4 and E1.2 tests. Build a versioned education content model, content source citations, publication state, API integration, course catalog and lesson pages. Write and seed authentic Spanish beginner courses A01-A04 with at least 3 substantive lessons per module, each including objectives, explanation, examples, risk/common mistake and an exercise. Also add an Academy Resources & Masters tab with at least four sourced external-tool profiles and three public trader/methodology profiles, each with dated official/public sources, use cases, limits and no unverified performance rankings. Add tests for publication/version visibility and an actual learner walkthrough. Do not implement E1.3 yet. Run all relevant checks and update status with proof.
```

## E1.3 - Glossary, quizzes, progress

```text
Continue SmallCap Lab with E1.3 ONLY. Add at least 40 useful and verified glossary entries with clear definitions/examples, four complete graded quizzes with explanation of answers, persistent per-user progress and quiz attempts. Build the responsive UI and backend end-to-end; test two isolated users, refresh/re-login persistence, answer scoring and authorization. Do not implement the AI tutor yet. Show the learner journey and record actual test results and changed files.
```

## E1.4 - Evidence-based mentor

```text
Continue SmallCap Lab with E1.4 ONLY. Build a source-cited AI mentor over versioned educational content using a provider adapter and explicit retrieval/citations. Protect PII, secrets, user-level access, prompt injection and spend/rate budgets. When no paid AI credentials exist, use an honest disabled/offline reference mode; do not fake model answers and do not purchase access. Test citations, unsupported factual questions, cross-user isolation and failure recovery. Update docs/status with verified results.
```

## E1.5 - Foundation hardening

```text
Continue SmallCap Lab with E1.5 ONLY. Audit real UI accessibility, responsive behavior, secure auth/session settings, error states, rate limiting, API validation, migration repeatability, documentation and the full E1 regression suite. Fix failing tests and demonstrate the E1 beginner journey from user creation to lessons, quizzes, glossary, progress and mentor fallback/availability. No E2 implementation. Report PASS/FAIL/NOT RUN by acceptance criterion.
```

## E2.1 - Time-series domain and adversarial synthetic data

```text
Continue SmallCap Lab with E2.1 ONLY. Implement stable Instrument IDs, historical SymbolHistory, daily OHLCV raw bar schema, CorporateAction, PIT fundamental/float observation metadata, DatasetSnapshot and QualityReport with migrations and typed APIs. Create well-labeled deterministic SYNTHETIC datasets covering changes of ticker, delisting, gaps, splits, holidays and delayed publications. Write stringent tests for temporal filtering, identity, integrity and missing data. No market-data vendor account purchases or fabricated 'real' data.
```

## E2.2 - Provider evaluation and ingestion

```text
Continue SmallCap Lab with E2.2 ONLY. First produce a scored evidence-based market data provider decision covering delisted history, PIT coverage, raw/adjusted prices, corporate actions, publication timestamps, user/commercial license rights and estimated cost. Do not purchase or assume access. Build the generic provider interface, rate-limited and idempotent ingestion, a SEC EDGAR adapter with legitimate source times, provenance and quality registry. If credentials/license are missing, use transparent synthetic/offline mode and list exact blockers before real data is ingested. Test replayable ingestion and source metadata.
```

## E2.3 - Instrument explorer

```text
Continue SmallCap Lab with E2.3 ONLY. Build a usable historical instrument search/detail frontend on the existing backend with daily OHLCV charts, source details, raw/adjusted semantics, splits, historical symbols and explicit as-of date. Hide future company names/events/labels and avoid revealing later survival status in historical mode. Show the data-coverage warning prominently, and label all synthetic fixtures. Add automated temporal and user-facing tests.
```

## E2.4 - Historical screener

```text
Continue SmallCap Lab with E2.4 ONLY. Implement a point-in-time historical screener on immutable dataset snapshots: filters for eligible instrument type/exchange, price, preceding ADV20, volume dollar value, 1/5/20 session changes, 20/50 highs, RVOL excluding current as appropriate, and PIT market cap ONLY where observed at the decision time. Capture excluded counts/reasons, as-of timestamp, source checksum, deterministic ordering, export CSV and saved runs. Do not substitute current floats or caps for missing past values. Test QA-02, QA-03, QA-08, QA-13 and no future leakage.
```

## E2.5 - Replay, notebook, quality gate

```text
Continue SmallCap Lab with E2.5 ONLY. Implement historical bar-by-bar replay with no future leakage through axis scaling, labels or hidden metadata; research case notes versioned per user; event/filing timeline with publication time; dataset quality cockpit with real coverage/blocker status. Run complete E2 regression on the labeled synthetic adversarial fixture and available licensed data, and verify reproducible screener snapshots and privacy. Explicitly distinguish which market-data claims remain unverified.
```

## E3.0 - Backtesting engine evaluation SPIKE

```text
Continue SmallCap Lab with E3.0 ONLY. Do not write the final engine yet. Create a deterministic finance fixture with manually derivable orders and outcomes and compare QuantConnect LEAN versus a limited maintainable Python daily backtest engine (where locally feasible) using scored criteria: PIT/universe, fill chronology, cash/fees, corporate actions/delistings, audit trail, deployment complexity, testing and licensing. Run a meaningful spike for each candidate or state precisely why unavailable. Select ONE architecture in an ADR; request approval only for genuinely new expenditure, not an ordinary technical default. Record choice, risks and test evidence.
```

## E3.1 - Strategy contract and wizard

```text
Continue SmallCap Lab with E3.1 ONLY. Implement typed versioned strategy DSL/JSON for daily long-only US equities, the strategy library, idea-to-strategy structured draft, wizard and human review. Reject ambiguous setups and arbitrary executable code. Validate known-at-time indicators, universe, entry/exit, sizing, portfolio caps, costs and OOS windows. Make saved strategy versions immutable with human-readable diffs, provenance and tests. No execution engine work beyond clearly required contracts.
```

## E3.2 - Chronological EOD simulator

```text
Continue SmallCap Lab with E3.2 ONLY using the engine approved in E3.0. Implement the actual chronological daily simulation engine, t-close signals -> t+1 open fills, cash/orders/position and cost accounting, liquidity and max position constraints, missing-bar behavior, competing signals, calendar, split/dividend/delisting policy and auditable rejection/fill records. Use only trusted/versioned snapshots and strictly labeled synthetic golden fixtures. Add hand-calculated exact output tests, no-look-ahead and reproducibility tests. Block unsupported corporate action or PIT cases instead of fabricating prices/fills. No live orders or brokers.
```

## E3.3 - Backtest UI, reports and trade inspector

```text
Continue SmallCap Lab with E3.3 ONLY. Implement valid run config, true worker status/failure state, strategy/data version manifest, result dashboard, equity/drawdown, cost breakdown, win rate, profit factor/expectancy with correct N/A, individual signal/order/fill/trade inspector and transparent warnings. Connect to actual simulator: no hardcoded fake profitability charts. Test metric arithmetic, 0-trade behavior, partial failures and export visibility.
```

## E3.4 - Robustness and E3 acceptance

```text
Continue SmallCap Lab with E3.4 ONLY. Build locked IS/OOS evaluation, sensitivity of nearby parameters, at least 3 cost/slippage scenarios, version comparisons, experiment journal and complete audit export (strategy, engine, data checksum, assumptions, costs and limitations). Enforce synthetic watermark and block overstated 'bias-free/profitable' results on incomplete universe/PIT data. Run PRD QA-01 through QA-15 with PASS/FAIL/NOT RUN/coverage-dependent evidence; fix failures and publish precise user walkthrough and limitations. Do not start E4 paper trading.
```

## Repair and acceptance feedback - use whenever a test fails

```text
The current milestone is NOT accepted yet. Read docs/ESTADO_PROYECTO.md, docs/PLAN_ENTREGAS_Y_PRUEBAS.md and the latest terminal/test output. Fix ONLY the failed acceptance criteria and any root-cause regression. Do not start a later milestone. Rerun the previously failing test and appropriate regression tests, update docs/TEST_EVIDENCE.md, and give me exact reproduction commands and observed PASS/FAIL/NOT RUN results. If a dependency is missing, tell me the precise installation/configuration step instead of claiming completion.
```

## Read-only status report, no edits

```text
Read CLAUDE.md, docs/ESTADO_PROYECTO.md and docs/TEST_EVIDENCE.md. Without editing files or running destructive commands, summarize exactly what has been implemented, which tests were actually executed, current blockers and the next single recommended increment. Do not implement anything yet.
```
