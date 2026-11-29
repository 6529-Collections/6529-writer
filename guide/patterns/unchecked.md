# A claim nobody checked

> Rule `unchecked` · judge only · developer, solidity and technical

A command that was never run, a flag `--help` does not list, a function the package does not export, output nobody saw. Run every command on the current build, copy flags from `--help` or the package file, and quote output from a real run or from the string in the source.

Ask: When did someone last run this, on which build?

| | Example |
| --- | --- |
| Flag | `pnpm verify --all`, which `package.json` does not define. |
| Better | `pnpm test:fork`, which starts Anvil on port 8546 and runs `test/fork/`. |

The Flag and Better rows are from the provenance writing guide.
