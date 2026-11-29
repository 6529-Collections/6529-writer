# A gas figure without its conditions

> Rule `gas-figure` · flagged · solidity and technical

A gas figure means nothing without the hardfork, the tool and what the transaction held. Without them a reader cannot repeat the measurement or compare it with their own.

Ask: Which hardfork, which tool, and what did the transaction contain?

| | Example |
| --- | --- |
| Flag | "Publishing a record costs about 200,000 gas." |
| Better | "On Anvil running the Osaka hardfork, a transaction publishing 60 new records without labels used 11,843,075 gas: about 197,000 per record." |

The Better row is from the 6529 Provenance writing guide.

The checker matches: A paragraph with a number next to "gas", on a page that names no hardfork (Osaka, Prague, Pectra, Cancun, Fusaka, Glamsterdam and others), tool (Anvil, Forge, Foundry, Hardhat, `eth_estimateGas`, `eth_simulateV1`) or network anywhere. A page that states its conditions once, for every figure on it, passes. The word "measured" alone is not a condition.
