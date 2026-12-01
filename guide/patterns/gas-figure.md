# A gas figure without its conditions

> Rule `gas-figure` · flagged · solidity and technical

A gas figure means nothing without the hardfork, the tool and what the transaction held. Without them a reader cannot repeat the measurement or compare it with their own.

Ask: Which hardfork, which tool, and what did the transaction contain?

| | Example |
| --- | --- |
| Flag | "Publishing a record costs about 200,000 gas." |
| Better | "On Anvil running the Osaka hardfork, a transaction publishing 60 new records without labels used 11,843,075 gas: about 197,000 per record." |

The Better row is from the 6529 Provenance writing guide.

The checker matches a paragraph with a number next to "gas", on a page that names none of these anywhere:

- a hardfork: Osaka, Prague, Pectra, Cancun, Dencun, Shanghai, Fusaka, Glamsterdam, London, Berlin, Istanbul or Paris;
- a tool: Anvil, Forge, Foundry, Hardhat, Tenderly, `eth_estimateGas`, `eth_simulateV1`, a gas report or a snapshot;
- a test network or a fork: Sepolia, Holesky, Hoodi or a mainnet fork.

A page that states its conditions once, for every figure on it, passes. The word "measured" alone is not a condition. Neither is "mainnet" alone: a status line names it ("not deployed on mainnet") as often as a measurement does, so name the hardfork or the tool as well.
