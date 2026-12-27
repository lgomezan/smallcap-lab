# Market data policy baseline

## Status

Only a reference policy. No real-market vendor or licensed historical dataset is currently present in this kit. Synthetic fixtures may be developed as explicitly labeled teaching/QA assets during E2/E3.

## Rules

1. Do not invent OHLCV, shares outstanding, float, free float, news, historical holdings or performance and label them as market data.
2. All fixtures and reports produced from them MUST show `SINTETICO/DEMO` throughout the UI, API and export.
3. Persist provider, document URL, timestamp of exchange event, timestamp of publication and availability, timestamp of ingestion, immutable snapshot/hash, usage rights and quality checks where they apply.
4. Do not use present-day constituents, market cap or free float to filter a universe at a past date. Handle historical delistings/ticker changes explicitly.
5. Maintain raw price data plus documented corporate-action adjustments; never mix adjusted analytics with raw fills without tested mapping.
6. Missing data are unknown, not zero and not stale-price forward-fill. Report how many instruments are excluded and why.
7. A real-world backtest is conclusive only to the degree justified by provider rights, data coverage, temporal correctness and execution assumptions. Block or label runs exploratory when these cannot be established.
8. Never expose vendor credentials or privately licensed datasets via public hosting, Git, logs or a future multiuser product without explicit legal authorization.

After E2.2, extend this file with provider-specific contractual limitations, tests, date coverage and acquisition economics. After E3.0, document all simulator price/fill policies.
