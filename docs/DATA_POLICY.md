# Market data policy baseline

## Status

No real-market vendor or licensed historical dataset is present. The provider comparison, with contractual limits and evidence, is in `PROVEEDORES_DE_DATOS.md`. Synthetic fixtures may be developed as explicitly labeled teaching/QA assets during E2/E3.

## Rules

1. Do not invent OHLCV, shares outstanding, float, free float, news, historical holdings or performance and label them as market data.
2. All fixtures and reports produced from them MUST show `SINTETICO/DEMO` throughout the UI, API and export.
3. Persist provider, document URL, timestamp of exchange event, timestamp of publication and availability, timestamp of ingestion, immutable snapshot/hash, usage rights and quality checks where they apply.
4. Do not use present-day constituents, market cap or free float to filter a universe at a past date. Handle historical delistings/ticker changes explicitly.
5. Maintain raw price data plus documented corporate-action adjustments; never mix adjusted analytics with raw fills without tested mapping.
6. Missing data are unknown, not zero and not stale-price forward-fill. Report how many instruments are excluded and why.
7. A real-world backtest is conclusive only to the degree justified by provider rights, data coverage, temporal correctness and execution assumptions. Block or label runs exploratory when these cannot be established.
8. Never expose vendor credentials or privately licensed datasets via public hosting, Git, logs or a future multiuser product without explicit legal authorization.

9. (E2.2) Every ingestion keeps the original answers with their URL, time and SHA-256. Credentials travel in headers, never in stored URLs.
10. (E2.2) A SEC filing is available at the latest reading of its acceptance time and never before 6:00 New York of its filing date. Draft registrations and SEC correspondence (`DRS`, `DRS/A`, `DRSLTR`, `CORRESP`, `UPLOAD`) are released weeks later at an unknown date: stored, never served.
11. (E2.2) A provider under a personal licence may not feed screens that other people can see, nor may its tables be sent to a hosted AI service.
12. (ADR-068) A source that is neither synthetic nor redistributable is closed to every account, administrators included, until its licence holder is named from the console. There is one holder per source.

After E3.0, document all simulator price/fill policies.
