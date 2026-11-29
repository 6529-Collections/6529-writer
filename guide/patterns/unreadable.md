# A file the check could not read

> Rule `unreadable` · strict · all voices

A configured file that is not valid JSON, or that is larger than the check reads, has strings
nobody checked. The check reports the file instead of passing it in silence, and the report spans
every line, so a change to any line of the file shows it.

Ask: Does the file parse, and does it belong in the check at its size?

| | Example |
| --- | --- |
| Flag | A configured JSON file with a missing comma. |
| Better | The same file with the comma, so its strings are checked. |
| Keep | A large data file the config does not name. |

The checker matches: a configured JSON file that does not parse, and any file over 1,000,000 bytes.
