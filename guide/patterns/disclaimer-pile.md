# A pile of disclaimers

> Rule `disclaimer-pile` · strict · all voices but interface

One paragraph that stacks an audit disclaimer, a deployment disclaimer, a reliance warning and a denial ("it is not the Museum's record") reads as fear of the reader. Give one status line, with each limit stated once where it matters.

Ask: Which single status line tells the reader what they need before they rely on it?

| | Example |
| --- | --- |
| Flag | "Status: pre-audit, and not deployed on mainnet. Do not rely on it for a public record." |
| Better | "Release 1.0 runs on Sepolia only and has not been audited, with no audit planned." |

The Flag and Better rows are from the checker's tests in 6529 Provenance.

The checker matches: A paragraph or list item with three of four kinds: audit ("pre-audit", "not audited"), deployment ("not on mainnet", "Sepolia only", "testnet"), reliance ("do not rely", "not ready") and denial ("it is not the").
