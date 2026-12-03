# Solidity and blockchain

Contracts hold money and records, and every finalized transaction that changes them stays in the
chain's history. A contract's texts are read by people deciding whether to trust it: auditors,
integrators, signers and the institutions that deploy them. NatSpec, custom errors, specifications,
security notes, gas figures and deployment records follow the [developer voice](developer.md) and
the core guide, with these rules added.

## Security and permanence claims name the threat, the mechanism and the limit

Every claim that something is safe, private, permanent or cannot be changed says what an attacker
or an owner cannot do, what stops them, and what the mechanism does not cover, in the same
paragraph. SECURITY.md lists every known limit.

- Bad: "Records are stored permanently on Ethereum."
- Good: "Each version's content hash, schema and publisher stay in contract state for as long as
  Ethereum runs. The owner can delete a version's CID, Arweave ID and label from state, but the
  transaction that published them stays in the chain's history, where any archive node can read
  it."
- Bad: "Only the museum can write."
- Good: "Writes revert unless the caller is the owner or an authorized publisher key. A stolen
  publisher key can publish until the owner revokes it; every version it published stays
  attributed to it."

## Audit and deployment status

A contract's audit and deployment status is a fact, stated once where the reader needs it:
"Release `v1.0.0-beta.1` runs on Sepolia. It has not been audited, and no audit is planned." Never
write that a contract is audited, on mainnet, or about to be, unless it is. A repository lists the
claims that are untrue for it in `false_claims`, in `.6529-writer.json` at its root, and
`6529-writer check` finds them.

## NatSpec

`@notice` says what the function does for its caller, in the present tense. `@dev` says what an
implementer must know: an invariant, an ordering, a gas bound. `@param` and `@return` give units
and ranges. Each function lists the errors it reverts with and when.

## Custom errors carry values

A custom error names what failed and carries the values a caller needs to fix the call:
`VersionMismatch(subjectId, expected, actual)`, not `InvalidInput()`.

## Gas figures name the hardfork, the tool and what was measured

- Bad: "Publishing is cheap."
- Good: "On Anvil running the Osaka hardfork, a transaction publishing 60 new records without
  labels used 11,843,075 gas: about 197,000 per record."

A figure from a network names the network, the block or the date, and the transaction. Gas comes
from the chain or the tool, never from a guess.

## Specifications

A specification states the contract's behavior in enough detail for a second implementation. Each
rule is a present-tense fact with an ID, such as `PUB-3`, and names the tests that check it. Pages
cite rules by their IDs, from a specification every reader can open.

## Deployments and amounts

A deployment record gives the network, the address in full and checksummed, the block, the
contract tag and the deployer. Amounts of ether carry their unit: 0.06529 ETH. Addresses and hashes
appear in full in reference text; a summary may shorten them only where the full value is one
click away.
