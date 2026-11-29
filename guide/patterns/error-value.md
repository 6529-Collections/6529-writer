# Errors that do not carry the value

> Rule `error-value` · judge only · developer and solidity

An error names what failed and carries the values a caller needs to fix the call: `VersionMismatch(subjectId, expected, actual)`, not `InvalidInput()`. A script or checker message names what failed, with the value, and what to do next.

Ask: Could the caller fix the call from this error alone?

| | Example |
| --- | --- |
| Flag | "Invalid input." |
| Better | "hash algorithm 3 is not defined by the registry" |

The Flag and Better rows are from the provenance writing guides.
