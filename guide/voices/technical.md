# Technical

Documentation for integrators, publishers and operators is read by people with a task: build a
viewer, sign a release, run a node, check a record by hand. They know their own field. They have not
read the code. They follow the steps literally, so every step has to work as written. The core guide
holds; these rules add to it.

## Know who reads each page

Name the readers of each kind of page in the repository's index, and write each page for its
reader. Integrators build on the code and know the platform it runs on. Publishers and signers
answer for what the system holds; they need to know what they are about to approve. Operators run
the system and need to know what failure looks like. Developers and auditors read the
contributor pages and the code.

## Write to "you", in the present tense

Address the reader as "you", and name the actor in every sentence: "You deploy a registry once per
institution." "`verifyBytes` returns `digestMatch: false`." Use the imperative for steps.

## Steps

- Prerequisites come before step 1: the versions, the accounts, the files.
- A sequence of steps is a numbered list, one action per step.
- Every command was run on the current build, and its flags come from `--help`.
- The output that matters is shown, from a real run.
- Each step that can fail says what failure looks like and what to do.
- The page says how to tell that the task succeeded.

## One page, one job

A page is a tutorial, a how-to, a reference or an explanation, and each fact has one owner page, as
[the core guide](../core.md#18-one-page-one-job) sets out. A how-to gives steps and links to the
reasons; a reference describes; an explanation gives the reasons. Release history, who built which
part and test logs belong on none of them.

## Say what was tested

A page that describes a feature says how it was tested, or that it was not. "The unit tests
compare SafeTx hashes with a transaction the test Safe executed on Sepolia. Nothing from this
package has been proposed to a live Safe Transaction Service."

## Specifications

A specification is a reference written for a second implementer. Each rule is a present-tense
fact, with an ID, and says enough to build a second implementation; vectors and examples show it.
Nothing in a specification is aspirational: a rule that is not built is marked as not built.

## Comparisons go last

Say what the design gives its users first. A comparison with another system goes in the last
third of the page, briefly, and never in a README.
