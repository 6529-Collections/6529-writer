# A feature with no word on testing

> Rule `untested` · judge only · developer, solidity and technical

A page that describes a feature says how it was tested, or that it was not. A reader under no obligation to trust the project needs to know which parts ran and which exist only as code.

Ask: What ran, where, and what has never run?

| | Example |
| --- | --- |
| Flag | "SafeTxs work with the Safe Transaction Service." |
| Better | "The unit tests compare SafeTx hashes with a transaction the test Safe executed on Sepolia. Nothing from this package has been proposed to a live Safe Transaction Service." |

The Flag and Better rows are from the provenance writing guide.
