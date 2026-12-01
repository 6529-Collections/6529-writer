# A claim the repository says is untrue

> Rule `false-claim` · flagged · all voices

Some claims are known to be untrue for a repository: that 6529 Provenance is audited, or that it is on mainnet. The config lists each one with the reason, and the rule finds a sentence that makes the claim without a negation before it. An untrue statement fails a text outright, so a repository that lists its false claims usually raises this rule to strict.

Ask: Is this sentence true today, and where is the record that shows it?

| | Example |
| --- | --- |
| Flag | "The registry is audited and deployed on Ethereum mainnet." |
| Better | "The registry runs on Sepolia. It has not been audited, and no audit is planned." |
| Keep | "The contract has not been audited." The negation before the claim keeps it. |

The Flag and Better rows follow the status of 6529 Provenance on 29 November 2026.

The checker matches: Each `claim` pattern in the config's `false_claims`, unless a negation ("not", "no", "never", "without", "cannot", "yet to", "before") comes before it in the same clause. Each match is read on its own, so a negated first clause does not cover an affirmative second one. A clause ends at a comma, a colon, a semicolon, "but", "while", "although" and the like, and at "and" or "or" before a verb or a subject. So "It has no lid and is audited" is a hit, while "It has never been audited or deployed" passes.
