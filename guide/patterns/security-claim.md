# A security claim without its limit

> Rule `security-claim` · judge only · developer, solidity, technical and editorial

Never write "secure", "safe", "private", "verified", "immutable" or "trustless" on their own. Name the threat, the mechanism that stops it, and the limit, in the same paragraph; list every known limit in SECURITY.md.

Ask: What can an attacker not do, what stops them, and what does the mechanism not cover?

| | Example |
| --- | --- |
| Flag | "Verified content is authentic." |
| Better | "A match shows that the fetched bytes hash to the digest the registry holds for that version. It does not show that what they say is true, and it trusts the RPC endpoint that returned the digest." |

The Flag and Better rows are from the provenance writing guide.
