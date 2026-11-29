# Comments that narrate the code

> Rule `comment` · judge only · developer and solidity

A comment says why, or what the code cannot show: a limit, an invariant, a unit, an error the caller must handle. NatSpec says what a function does for its caller, and a TODO names what is missing and why it waits. A comment that restates the code, narrates a change ("now uses X instead of Y") or tells how the code was reviewed gives the reader nothing the code did not.

Ask: What would a reader of the code not know without this comment?

| | Example |
| --- | --- |
| Flag | "// Loop over the versions and clear each one." |
| Better | "// Already deleted versions cost one storage read, so the owner can delete a long history in pieces." |

The Flag and Better rows are from the 6529 Provenance writing guide.
